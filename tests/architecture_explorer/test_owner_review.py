from copy import deepcopy
import hashlib
import json
import subprocess

import pytest

from booktrans.architecture_explorer.owner_review import prepare_owner_review_request
from booktrans.architecture_explorer.generator import ExplorerInputError
from test_v4_batch_review import _batch
from test_v4_relationship_review import _definition, _explorer, _node_definition


@pytest.fixture
def review_inputs(tmp_path):
    repository = tmp_path / "repository"
    repository.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repository, check=True)
    subprocess.run(
        ["git", "-c", "user.name=Review Fixture", "-c", "user.email=review@example.test",
         "commit", "-q", "--allow-empty", "-m", "Pinned source"],
        cwd=repository,
        check=True,
    )
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repository, text=True).strip()
    tree = subprocess.check_output(["git", "rev-parse", "HEAD^{tree}"], cwd=repository, text=True).strip()
    project_id = "translate"
    explorer = _explorer()
    explorer["project_id"] = project_id
    explorer["source_facts"]["source_snapshot"]["revision"] = revision
    files = [tmp_path / f"{name}.json" for name in ("review", "import", "build")]
    for path in files:
        path.write_text(json.dumps(explorer), encoding="utf-8")
    nodes, relationships = _node_definition(), _definition()
    for definitions in (nodes, relationships):
        definitions["definitions"][0]["reviewed_source_snapshot"]["revision"] = revision
    publish = tmp_path / "published"
    publish.mkdir()
    return {
        "repository": repository,
        "project_id": project_id,
        "review_data": files[0],
        "import_data": files[1],
        "build_data": files[2],
        "publish_target": publish,
        "node_definitions": nodes,
        "relationship_definitions": relationships,
        "analysis": {key: item["analysis"] for key, item in _batch()["objects"].items()},
    }, revision, tree


def test_prepare_binds_exact_checkout_and_all_review_and_publish_inputs(review_inputs):
    inputs, revision, tree = review_inputs
    request = prepare_owner_review_request(**inputs)

    assert request["project_id"] == "translate"
    assert request["source"]["revision"] == revision
    assert request["source"]["tree"] == tree
    assert request["publish_target"] == str(inputs["publish_target"].resolve())
    for name in ("review_data", "import_data", "build_data"):
        assert request[name] == {
            "path": str(inputs[name].resolve()),
            "sha256": hashlib.sha256(inputs[name].read_bytes()).hexdigest(),
        }
    assert set(request["batch"]["objects"]) == {
        "candidate-node::worker-entry", "candidate-collaboration::relationship-under-review",
    }


def test_prepare_cli_keeps_mismatched_import_targets_out_of_the_owner_inbox(review_inputs, tmp_path):
    from booktrans.architecture_explorer.owner_review import main

    inputs, _, _ = review_inputs
    bad_target = json.loads(inputs["import_data"].read_text(encoding="utf-8"))
    bad_target["source_facts"]["source_snapshot"]["revision"] = "0" * 40
    inputs["import_data"].write_text(json.dumps(bad_target), encoding="utf-8")
    paths = {}
    for field in ("node_definitions", "relationship_definitions", "analysis"):
        paths[field] = tmp_path / f"{field}.json"
        paths[field].write_text(json.dumps(inputs[field]), encoding="utf-8")
    args = ["prepare", "--project-id", "translate", "--output", "output/owner-review.json"]
    for field in ("repository", "review_data", "import_data", "build_data", "publish_target"):
        args.extend(["--" + field.replace("_", "-"), str(inputs[field])])
    for field in paths:
        args.extend(["--" + field.replace("_", "-"), str(paths[field])])

    with pytest.raises(ExplorerInputError, match=r"SOURCE_SNAPSHOT: IMPORT_TARGET"):
        main(args)
    assert not (inputs["repository"] / "output").exists()


def test_one_local_submission_persists_and_retry_reads_the_same_scoped_decisions(review_inputs, tmp_path):
    from booktrans.architecture_explorer.owner_review import (
        read_owner_review_confirmation,
        submit_owner_review_confirmation,
    )

    inputs, _, _ = review_inputs
    request = prepare_owner_review_request(**inputs)
    record = tmp_path / "confirmation.json"
    decisions = {
        "candidate-node::worker-entry": {
            "result": "APPROVED", "reason": "静态职责有依据", "scope": "FULL_PACKET",
        },
        "candidate-collaboration::relationship-under-review": {
            "result": "DEFERRED", "reason": "需补读运行时限制",
        },
    }

    with pytest.raises(ExplorerInputError, match="No local confirmation"):
        read_owner_review_confirmation(record, request)
    submitted = submit_owner_review_confirmation(inputs["repository"], request, decisions, record)
    original_bytes = record.read_bytes()
    assert submitted["source"] == "local-human-confirmation"
    assert submitted["purpose"] == "import-and-publish"
    assert submitted["decisions"] == decisions
    assert submitted["request"] == request
    assert read_owner_review_confirmation(record, request) == submitted
    assert submit_owner_review_confirmation(inputs["repository"], request, decisions, record) == submitted
    assert record.read_bytes() == original_bytes


def test_changed_inputs_after_preview_block_submission(review_inputs, tmp_path):
    from booktrans.architecture_explorer.owner_review import submit_owner_review_confirmation

    inputs, _, _ = review_inputs
    request = prepare_owner_review_request(**inputs)
    target = tmp_path / "confirmation.json"
    decisions = {key: {"result": "REJECTED", "reason": "证据不足"} for key in request["batch"]["objects"]}
    with inputs["build_data"].open("a", encoding="utf-8") as stream:
        stream.write("\n")
    with pytest.raises(ExplorerInputError, match="BUILD_DATA: input changed"):
        submit_owner_review_confirmation(inputs["repository"], request, decisions, target)
    assert not target.exists()


def test_reader_refuses_unsubmitted_or_changed_scope_and_cross_project_requests(review_inputs, tmp_path):
    from booktrans.architecture_explorer.owner_review import (
        read_owner_review_confirmation,
        submit_owner_review_confirmation,
    )

    inputs, _, _ = review_inputs
    request = prepare_owner_review_request(**inputs)
    target = tmp_path / "confirmation.json"
    target.write_text(json.dumps(request), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="Expected a submitted local confirmation"):
        read_owner_review_confirmation(target, request)
    target.unlink()
    decisions = {key: {"result": "REJECTED", "reason": "证据不足"} for key in request["batch"]["objects"]}
    node = "candidate-node::worker-entry"
    decisions[node] = {"result": "APPROVED", "scope": "FULL_PACKET", "reason": "认可完整静态范围"}
    saved = submit_owner_review_confirmation(inputs["repository"], request, decisions, target)
    altered_decisions = {**decisions, node: {**decisions[node], "scope": "RESPONSIBILITY_ONLY"}}
    with pytest.raises(ExplorerInputError, match="full Packet"):
        submit_owner_review_confirmation(inputs["repository"], request, altered_decisions, target)
    assert read_owner_review_confirmation(target, request) == saved

    other = {**inputs, "project_id": "itsdangerous"}
    for role in ("review_data", "import_data", "build_data"):
        doc = json.loads(inputs[role].read_text(encoding="utf-8"))
        other[role] = tmp_path / f"other-{role}.json"
        other[role].write_text(json.dumps({**doc, "project_id": "itsdangerous"}), encoding="utf-8")
    same_ids_other_project = prepare_owner_review_request(**other)
    with pytest.raises(ExplorerInputError, match="differs from the expected project"):
        read_owner_review_confirmation(target, same_ids_other_project)

    altered_record = deepcopy(saved)
    altered_record["decisions"][node]["scope"] = "RESPONSIBILITY_ONLY"
    target.write_text(json.dumps(altered_record), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="content changed"):
        read_owner_review_confirmation(target, request)


@pytest.mark.parametrize("responses", [("APPROVED", "APPROVED"), ("APPROVED", "DEFERRED"), ("APPROVED", None)])
def test_conversation_submission_is_bound_to_the_preview_and_preserves_omissions(
    review_inputs, tmp_path, capsys, responses,
):
    from booktrans.architecture_explorer.owner_review import main, read_owner_review_confirmation

    inputs, _, _ = review_inputs
    repository = inputs["repository"]
    request = prepare_owner_review_request(**inputs)
    # Keep the fixture checkout clean while the real CLI writes beneath output.
    (repository / ".git" / "info" / "exclude").write_text("output/\n", encoding="utf-8")
    folder = repository / "output"
    folder.mkdir()
    request_path = folder / "request.json"
    request_path.write_text(json.dumps(request), encoding="utf-8")
    args = ["--repository", str(repository), "--request", str(request_path)]
    assert main(["preview", *args]) == 0
    preview = json.loads(capsys.readouterr().out)
    assert [item["number"] for item in preview["objects"]] == [1, 2]
    assert "共用 Evidence" in preview["materials"]
    assert "审核附录" not in preview["materials"]
    assert main(["preview", *args, "--details"]) == 0
    assert "审核附录" in json.loads(capsys.readouterr().out)["materials"]
    decisions = {
        item["key"]: {"result": response}
        for item, response in zip(preview["objects"], responses) if response is not None
    }
    selected = tmp_path / "decisions.json"
    selected.write_text(json.dumps(decisions), encoding="utf-8")
    with pytest.raises(SystemExit):
        main(["submit", *args, "--decisions", str(selected), "--request-sha256", preview["request_sha256"]])
    submit = ["submit", *args, "--decisions", str(selected), "--publish", "--request-sha256"]
    with pytest.raises(ExplorerInputError, match="displayed review batch"):
        main([*submit, "0" * 64])
    assert not list(folder.glob("local-confirmation-*.json"))
    assert main([*submit, preview["request_sha256"]]) == 0
    record_path, = folder.glob("local-confirmation-*.json")
    original = record_path.read_bytes()
    record = read_owner_review_confirmation(record_path, request)
    assert set(record["decisions"]) == set(decisions)
    assert all("reason" not in value for value in record["decisions"].values())
    assert record["decisions"][preview["objects"][0]["key"]]["scope"] == "FULL_PACKET"
    assert main([*submit, preview["request_sha256"]]) == 0
    assert record_path.read_bytes() == original
