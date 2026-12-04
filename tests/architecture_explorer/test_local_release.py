"""Exercise local publication through the public consumer and offline entries."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import threading

import pytest

from booktrans.architecture_explorer.generator import ExplorerInputError
from booktrans.architecture_explorer.local_release import main, publish_local_reviews, rollback_local_release
from booktrans.architecture_explorer.owner_review import (
    owner_review_confirmation_path,
    prepare_owner_review_request,
    submit_owner_review_confirmation,
)
from booktrans.architecture_explorer.source_primitives import canonical_bytes
from test_owner_review import review_inputs


NODE = "candidate-node::worker-entry"
RELATIONSHIP = "candidate-collaboration::relationship-under-review"
APPROVED = {"result": "APPROVED", "scope": "FULL_PACKET"}


@pytest.fixture
def release_inputs(review_inputs):
    inputs, _, _ = review_inputs
    data = json.loads(inputs["build_data"].read_bytes())
    data["architecture"] = {"modules": [{"id": "production-control"}], "relationships": []}
    data["navigation"]["root"] = {"id": "top-level", "name": "Root"}
    data["navigation"]["drilldowns"][0].update(name="Control", coverage_note="Fixture")
    facts = data["source_facts"]
    fact = facts.pop("fixture")
    facts.update(
        modules=[{"path": fact["evidence"]["path"], "direct_imports": [], "entries": [fact]}],
        powershell_scripts=[], python_definition_index={"files": []}, python_call_facts={"files": []},
    )
    del facts["deterministic_facts_sha256"]
    facts["deterministic_facts_sha256"] = hashlib.sha256(canonical_bytes(facts)).hexdigest()
    for name in ("build_data", "import_data", "review_data"):
        inputs[name].write_text(json.dumps(data), encoding="utf-8")
    return inputs


def submit(inputs, decisions, *, edit_input=False):
    if edit_input:
        # A distinct review binding with byte-identical data and the same source.
        original = inputs["review_data"]
        copy = original.with_name(f"another-{original.name}")
        copy.write_bytes(original.read_bytes())
        inputs = {**inputs, "review_data": copy}
    request = prepare_owner_review_request(**inputs)
    record = submit_owner_review_confirmation(inputs["repository"], request, decisions)
    return request, record


def publish(inputs, request, **kwargs):
    return publish_local_reviews(
        repository=inputs["repository"], request=request,
        node_definitions=inputs["node_definitions"], relationship_definitions=inputs["relationship_definitions"],
        **kwargs,
    )


def read_entries(inputs):
    root = inputs["publish_target"]
    pointer = json.loads((root / "active.js").read_text().removeprefix("window.explorerRelease = ").strip().removesuffix(";"))
    data = []
    for entry, suffix in (("standalone", "standalone"), ("bundle", "bundle/translate")):
        assert '../active.js' in (root / entry / "index.html").read_text(encoding="utf-8")
        path = root / "versions" / pointer["active"][:24] / suffix / "explorer-data.js"
        payload = path.read_text(encoding="utf-8").removeprefix("window.ARCHITECTURE_EXPLORER_DATA = ").strip()
        data.append(json.loads(payload.removesuffix(";")))
    assert data[0]["local_release"] == data[1]["local_release"]
    assert data[0]["node_review_projection"] == data[1]["node_review_projection"]
    assert data[0]["review_projection"] == data[1]["review_projection"]
    return pointer, data[0]


def test_published_approvals_are_read_through_both_fixed_entries(release_inputs):
    inputs = release_inputs
    request, record = submit(inputs, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    result = publish(inputs, request)
    pointer, data = read_entries(inputs)
    assert result["status"] == "published"
    assert pointer["active"] == record["confirmation_id"]
    for key in (NODE, RELATIONSHIP):
        item = result["objects"][key]
        assert (item["result"], item["state"]) == ("APPROVED", "current")
        assert item["source"]["status"] == "local-human-confirmation"
        assert item["source"]["scope"] == "FULL_PACKET"
        assert "reason" not in item["source"]
        assert item["evidence_ids"]
    assert data["view_projection"]["node_index"]["worker-entry"]["review"]["result"] == "APPROVED"
    assert publish(inputs, request)["status"] == "already-published"
    assert len(list((inputs["publish_target"] / "imports").glob("*/objects/*/decision.json"))) == 2

    original = inputs["review_data"]
    unsubmitted_data = original.with_name("unsubmitted.json")
    unsubmitted_data.write_bytes(original.read_bytes())
    unsubmitted = prepare_owner_review_request(**{**inputs, "review_data": unsubmitted_data})
    with pytest.raises(ExplorerInputError, match=f"effective release {record['confirmation_id']}.*No local confirmation"):
        publish(inputs, unsubmitted)


def test_unsubmitted_changed_and_cross_project_material_never_switches(release_inputs):
    inputs = release_inputs
    with pytest.raises(ExplorerInputError, match="No local confirmation"):
        publish(inputs, prepare_owner_review_request(**inputs))
    request, _ = submit(inputs, {NODE: APPROVED})
    with pytest.raises(ExplorerInputError, match="requires the translate project"):
        publish(inputs, {**request, "project_id": "itsdangerous"})
    build = inputs["build_data"]
    original = build.read_bytes()
    build.write_bytes(original + b"\n")
    with pytest.raises(ExplorerInputError, match="input changed"):
        publish(inputs, request)
    build.write_bytes(original)
    slot = owner_review_confirmation_path(inputs["repository"], request)
    tampered = json.loads(slot.read_bytes())
    tampered["decisions"][NODE]["scope"] = "SUBSET"
    slot.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="record content changed"):
        publish(inputs, request)
    assert not any(inputs["publish_target"].iterdir())

    foreign = json.loads(original)
    foreign["project"] = {"id": "itsdangerous"}
    build.write_text(json.dumps(foreign), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="belongs to another project"):
        prepare_owner_review_request(**inputs)


@pytest.mark.parametrize("interrupt", ["after-object-staged", "before-bundle", "before-switch", "after-switch"])
def test_same_confirmation_recovers_and_rollback_keeps_decision_history(release_inputs, interrupt):
    inputs = release_inputs
    initial, older = submit(inputs, {NODE: APPROVED})
    publish(inputs, initial)
    second, newer = submit(inputs, {NODE: {"result": "DEFERRED"}, RELATIONSHIP: {"result": "REJECTED"}}, edit_input=True)

    def fault(phase, _):
        if phase == interrupt:
            raise InterruptedError("controlled interruption")

    with pytest.raises(ExplorerInputError, match="controlled interruption"):
        publish(inputs, second, fault_injector=fault)
    pointer, _ = read_entries(inputs)
    assert pointer["active"] == (newer if interrupt == "after-switch" else older)["confirmation_id"]
    if interrupt == "after-object-staged":
        assert len(list((inputs["publish_target"] / "imports").glob("*/import-manifest.json"))) == 1
    result = publish(inputs, second)
    pointer, data = read_entries(inputs)
    assert pointer["active"] == newer["confirmation_id"]
    assert result["objects"][NODE]["submitted"] == {"result": "DEFERRED"}
    assert data["view_projection"]["node_index"]["worker-entry"]["review"]["result"] == "APPROVED"
    assert result["objects"][RELATIONSHIP]["result"] == "REJECTED"
    assert result["objects"][RELATIONSHIP]["approved_scope"] == []
    with pytest.raises(ExplorerInputError, match="Late confirmation"):
        publish(inputs, initial)

    root = inputs["publish_target"]
    assert rollback_local_release(root)["confirmation_id"] == older["confirmation_id"]
    assert read_entries(inputs)[0]["active"] == older["confirmation_id"]
    assert len(list((root / "imports").glob("*/objects/*/decision.json"))) == 2
    with pytest.raises(ExplorerInputError, match="Late confirmation"):
        publish(inputs, second)


def test_rollback_recovers_when_the_active_site_is_corrupt(release_inputs):
    inputs = release_inputs
    initial, oldest = submit(inputs, {NODE: APPROVED})
    publish(inputs, initial)
    later, newest = submit(inputs, {RELATIONSHIP: APPROVED}, edit_input=True)
    publish(inputs, later)

    root = inputs["publish_target"]
    broken = root / "versions" / newest["confirmation_id"][:24] / "bundle/index.html"
    broken.write_text("<p>Interrupted disk write</p>", encoding="utf-8")
    assert rollback_local_release(root)["confirmation_id"] == oldest["confirmation_id"]
    assert read_entries(inputs)[0]["active"] == oldest["confirmation_id"]
    assert len(list((root / "imports").glob("*/import-manifest.json"))) == 2


def test_new_node_rejection_reevaluates_previously_approved_relationship(release_inputs):
    inputs = release_inputs
    initial, _ = submit(inputs, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    publish(inputs, initial)
    later, _ = submit(inputs, {NODE: {"result": "REJECTED"}}, edit_input=True)
    publish(inputs, later)

    _, data = read_entries(inputs)
    relation = data["view_projection"]["relationship_index"]["relationship-under-review"]["review"]
    assert (relation["result"], relation["state"]) == ("APPROVED", "unknown")
    assert relation["reasons"] == ["endpoint-rejection:worker-entry:rejection-basis-ambiguous"]


def test_concurrent_consumer_cannot_publish_a_partial_or_duplicate_batch(release_inputs):
    inputs = release_inputs
    request, record = submit(inputs, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    reached_staging, finish = threading.Event(), threading.Event()

    def pause(phase, _):
        if phase == "after-object-staged":
            reached_staging.set()
            assert finish.wait(15)

    with ThreadPoolExecutor(max_workers=2) as workers:
        winner = workers.submit(publish, inputs, request, fault_injector=pause)
        try:
            assert reached_staging.wait(15)
            with pytest.raises(ExplorerInputError, match="publication-lock failed"):
                publish(inputs, request)
            assert not (inputs["publish_target"] / "active.js").exists()
        finally:
            finish.set()
        assert winner.result()["status"] == "published"
    assert read_entries(inputs)[0]["active"] == record["confirmation_id"]
    assert publish(inputs, request)["status"] == "already-published"


def test_one_cli_submit_runs_automatic_release(release_inputs, tmp_path):
    inputs = release_inputs
    request = prepare_owner_review_request(**inputs)
    arguments = ["submit", "--repository", str(inputs["repository"]), "--publish",
                 "--request-sha256", request["request_sha256"]]
    for field, value in (("request", request), ("decisions", {NODE: {"result": "APPROVED"}}),
                         ("node-definitions", inputs["node_definitions"]),
                         ("relationship-definitions", inputs["relationship_definitions"])):
        path = tmp_path / f"{field}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        arguments.extend([f"--{field}", str(path)])
    assert main(arguments) == 0
    _, data = read_entries(inputs)
    assert data["view_projection"]["node_index"]["worker-entry"]["review"]["result"] == "APPROVED"
    assert data["view_projection"]["relationship_index"]["relationship-under-review"]["review"]["result"] == "Pending"
