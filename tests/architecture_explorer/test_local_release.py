"""Exercise local publication through the public consumer and offline entries."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from shutil import copytree
import subprocess
import threading

import pytest

from booktrans.architecture_explorer import review_trust, trusted_batch_review
from booktrans.architecture_explorer.batch_import import import_review_batch, read_published_review_batch
from booktrans.architecture_explorer.generator import ExplorerInputError
from booktrans.architecture_explorer.node_review_definitions import project_node_reviews, validate_node_review_definitions
from booktrans.architecture_explorer.node_review_v2_continuity import (
    evaluate_node_review_v2_state, update_node_review_v2_state,
)
from booktrans.architecture_explorer.local_release import (
    main, publish_local_reviews, publish_release_candidate, rollback_local_release,
)
from booktrans.architecture_explorer.owner_review import (
    owner_review_confirmation_path,
    prepare_owner_review_request,
    submit_owner_review_confirmation,
)
from booktrans.architecture_explorer.relationship_review import (
    evaluate_relationship_review_state,
    project_relationship_reviews,
    stable_review_object_key,
    update_relationship_review_state,
    validate_relationship_review_definitions,
)
from booktrans.architecture_explorer.review_source import review_source_sha256
from booktrans.architecture_explorer.source_primitives import canonical_bytes
from test_owner_review import review_inputs
from test_v4_batch_review import _freeze_fixture
from test_v4_trusted_batch_review import FakeGitHubReviewPublisher


NODE = "candidate-node::worker-entry"
RELATIONSHIP = "candidate-collaboration::relationship-under-review"
APPROVED = {"result": "APPROVED", "scope": "FULL_PACKET"}


@pytest.fixture
def release_inputs(review_inputs, tmp_path):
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
    return bind_v6_states(inputs, data, [], tmp_path / "initial-build")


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
    for index in ("node_index", "relationship_index"):
        projected = [
            {key: (item.get("review"), item.get("review_detail")) for key, item in page["view_projection"][index].items()}
            for page in data
        ]
        assert projected[0] == projected[1]
    return pointer, data[0]


def bind_v6_states(inputs, data, states, directory):
    page = directory / "standalone/explorer-data.json"
    page.parent.mkdir(parents=True)
    page.write_text(json.dumps(data), encoding="utf-8")
    derived = {}
    selections = {}
    for record, state in states:
        relative = record.directory.relative_to(record.directory.parents[1])
        path = directory / "state" / record.directory.parents[2].name / relative / "state.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(state.read_bytes())
        derived[path.relative_to(directory / "state").as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
        value = json.loads(state.read_bytes())
        key = stable_review_object_key(record.decision["object_key"])
        selections[key] = {"batch": record.directory.parents[2].name,
                           "state": value["state"], "continuity": value["continuity"]}
    revision, tree = subprocess.check_output(
        ["git", "rev-parse", "HEAD", "HEAD^{tree}"], cwd=inputs["repository"], text=True,
    ).splitlines()
    (directory / "provenance.json").write_text(json.dumps({
        "revision": revision, "tree": tree, "derived_inputs": derived, "review_state": selections,
        "assessed_at": "2026-11-26T12:00:00Z",
        "standalone": {page.name: hashlib.sha256(page.read_bytes()).hexdigest()},
    }), encoding="utf-8")
    return {**inputs, "build_data": page}


def test_published_approvals_are_read_through_both_fixed_entries(release_inputs):
    inputs = release_inputs
    request, record = submit(inputs, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    result = publish(inputs, request)
    pointer, data = read_entries(inputs)
    assert result["status"] == "published"
    assert pointer["active"] == result["version"]
    root = inputs["publish_target"] / "versions" / pointer["active"][:24]
    candidate_styles = (inputs["repository"] / "architecture-explorer/web/styles.css").read_bytes()
    for entry in ("standalone", "bundle/translate"):
        assert (root / entry / "styles.css").read_bytes() == candidate_styles
    assert data["local_release"]["confirmation_id"] == record["confirmation_id"]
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

    manifest_path = inputs["publish_target"] / "versions" / result["version"][:24] / "release.json"
    original_manifest = manifest_path.read_bytes()
    manifest = json.loads(original_manifest)
    manifest["source"]["revision"] = "0" * 40
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="different version"):
        publish(inputs, request)
    manifest_path.write_bytes(original_manifest)

    original = inputs["review_data"]
    unsubmitted_data = original.with_name("unsubmitted.json")
    unsubmitted_data.write_bytes(original.read_bytes())
    unsubmitted = prepare_owner_review_request(**{**inputs, "review_data": unsubmitted_data})
    with pytest.raises(ExplorerInputError, match=f"effective release {result['version']}.*No local confirmation"):
        publish(inputs, unsubmitted)


@pytest.mark.parametrize("interrupt_readback", [False, True])
def test_publish_reassesses_a_release_without_importing_another_decision(release_inputs, tmp_path, interrupt_readback):
    inputs = release_inputs
    request, _ = submit(inputs, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    original = publish(inputs, request)
    _, original_page = read_entries(inputs)
    root = inputs["publish_target"]
    imported = {p: p.read_bytes() for p in (root / "imports").rglob("*.json")}
    checkout = inputs["repository"]
    subprocess.run(["git", "commit", "--allow-empty", "-m", "Advance release snapshot"], cwd=checkout, check=True)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
    data = json.loads(inputs["build_data"].read_bytes())
    facts = data["source_facts"]
    facts["source_snapshot"]["revision"] = revision
    del facts["deterministic_facts_sha256"]
    facts["deterministic_facts_sha256"] = hashlib.sha256(canonical_bytes(facts)).hexdigest()
    target = bind_v6_states(inputs, data, [], tmp_path / "release-rebuild")["build_data"]
    build_digest = hashlib.sha256(target.read_bytes()).hexdigest()
    provenance = target.parents[1] / "provenance.json"
    provenance_digest = hashlib.sha256(provenance.read_bytes()).hexdigest()
    request_file = tmp_path / "original-request.json"
    request_file.write_text(json.dumps(request), encoding="utf-8")
    assert main(["publish", "--repository", str(checkout), "--request", str(request_file)]) == 1
    with pytest.raises(SystemExit) as rejected:
        main([
            "publish", "--repository", str(checkout), "--request", str(request_file),
            "--refresh-build", str(target), "--refresh-build-sha256", build_digest,
            "--refresh-provenance-sha256", provenance_digest,
        ])
    assert rejected.value.code == 2
    assert read_entries(inputs)[0]["active"] == original["version"]
    candidate = Path("output/selected-release")
    prepared = publish(inputs, None, prepare_refresh=(target, candidate))
    assert prepared["status"] == "prepared"
    assert read_entries(inputs)[0]["active"] == original["version"]
    promote = ["publish", "--repository", str(checkout), "--candidate", str(candidate)]
    assert main(promote) == 1
    assert main(promote + ["--candidate-version", original["version"]]) == 1
    authorize = promote + ["--candidate-version", prepared["version"]]
    assert main(authorize) == 1
    assert read_entries(inputs)[0]["active"] == original["version"]
    other = Path("output/other-release")
    (checkout / other).mkdir()
    with pytest.raises(ExplorerInputError, match="does not match the selected publication target"):
        publish_release_candidate(checkout, candidate, prepared["version"], isolated_release=other)
    styles = checkout / candidate / "standalone/styles.css"
    approved_styles = styles.read_bytes()
    styles.write_bytes(approved_styles + b"\n/* Changed after preparation */\n")
    assert main(authorize) == 1
    candidate_manifest = checkout / candidate / "release.json"
    approved_manifest = candidate_manifest.read_bytes()
    changed = json.loads(approved_manifest)
    changed["files"]["standalone/styles.css"] = hashlib.sha256(styles.read_bytes()).hexdigest()
    candidate_manifest.write_text(json.dumps(changed), encoding="utf-8")
    assert main(authorize) == 1
    assert read_entries(inputs)[0]["active"] == original["version"]
    candidate_manifest.write_bytes(approved_manifest)
    styles.write_bytes(approved_styles)
    # Activation must use the approved files even when a caller no longer has the render inputs.
    target.unlink()
    provenance.unlink()
    (checkout / "architecture-explorer/web/styles.css").write_bytes(b"/* Checkout changed */\n")

    if interrupt_readback:
        def fail_readback(phase, _):
            if phase == "after-switch":
                raise InterruptedError("controlled candidate readback interruption")

        with pytest.raises(
            ExplorerInputError, match=f"readback failed .*{prepared['version']}.*controlled candidate",
        ):
            publish_release_candidate(
                checkout, candidate, prepared["version"], submit=True, fault_injector=fail_readback,
            )
    else:
        assert main(["submit", *authorize[1:], "--publish"]) == 0
    pointer, page = read_entries(inputs)
    assert prepared["version"] == pointer["active"] != original["version"]
    published_path = root / "versions" / pointer["active"][:24]
    assert (published_path / "standalone/styles.css").read_bytes() == approved_styles
    assert (published_path / "bundle/translate/styles.css").read_bytes() == approved_styles
    assert page["local_release"]["source"]["revision"] == revision
    assert page["review_projection"] == original_page["review_projection"]
    assert {p: p.read_bytes() for p in (root / "imports").rglob("*.json")} == imported
    retry = publish_release_candidate(checkout, candidate, prepared["version"])
    assert retry["status"] == "already-published"
    confirmation_root = checkout / "output/architecture-explorer/local-confirmations/translate"
    confirmation, = confirmation_root.glob("release-confirmation-*.json")
    receipt = json.loads(confirmation.read_bytes())
    assert retry["authorization_id"] == receipt["confirmation_id"]
    assert receipt["version"] == prepared["version"]
    assert receipt["publish_target"] == str(root)
    assert "decisions" not in receipt
    manifest_path = published_path / "release.json"
    original_manifest = manifest_path.read_bytes()
    manifest = json.loads(original_manifest)
    manifest["source"]["revision"] = "0" * 40
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ExplorerInputError, match="different version"):
        publish_release_candidate(checkout, candidate, prepared["version"])
    manifest_path.write_bytes(original_manifest)
    assert rollback_local_release(root)["version"] == original["version"]
    assert read_entries(inputs)[1] == original_page
    with pytest.raises(ExplorerInputError, match="basis is no longer active"):
        publish_release_candidate(checkout, candidate, prepared["version"])


@pytest.mark.parametrize(
    ("approved", "omitted", "index", "object_id"),
    [
        (NODE, RELATIONSHIP, "relationship_index", "relationship-under-review"),
        (RELATIONSHIP, NODE, "node_index", "worker-entry"),
    ],
)
def test_translate_release_does_not_inherit_another_instances_local_decision(
    release_inputs, tmp_path, approved, omitted, index, object_id,
):
    source = release_inputs
    repository = tmp_path / "target"
    copytree(source["repository"], repository)
    request, _ = submit(source, {NODE: APPROVED, RELATIONSHIP: APPROVED})
    publish(source, request)
    _, source_page = read_entries(source)
    assert source_page["view_projection"][index][object_id]["review"]["result"] == "APPROVED"

    data = tmp_path / "source-instance.json"
    data.write_text(json.dumps(source_page), encoding="utf-8")
    target = {
        **source,
        "repository": repository,
        "publish_target": repository / source["publish_target"].relative_to(source["repository"]),
        "build_data": data,
        "import_data": data,
        "review_data": data,
    }
    request, _ = submit(target, {approved: APPROVED})
    with pytest.raises(ExplorerInputError, match="V6 build"):
        publish(target, request)
    assert not (target["publish_target"] / "active.js").exists()
    target = bind_v6_states(target, source_page, [], tmp_path / "complete")
    request, _ = submit(target, {approved: APPROVED})
    result = publish(target, request)
    _, target_page = read_entries(target)

    assert result["objects"][approved]["result"] == "APPROVED"
    assert result["objects"][omitted]["effective"]["result"] == "Pending"
    assert target_page["view_projection"][index][object_id]["review"]["approved_scope"] == []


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
    assert not any(item.name != ".publish.lock" for item in inputs["publish_target"].iterdir())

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

    with pytest.raises(ExplorerInputError, match="controlled interruption") as failure:
        publish(inputs, second, fault_injector=fault)
    active, visible = read_entries(inputs)
    assert visible["local_release"]["confirmation_id"] == (newer if interrupt == "after-switch" else older)["confirmation_id"]
    if interrupt == "after-switch":
        assert str(failure.value).startswith(f"readback failed (effective release {active['active']})")
    if interrupt == "after-object-staged":
        assert len(list((inputs["publish_target"] / "imports").glob("*/import-manifest.json"))) == 1
    if interrupt == "before-switch":
        for manifest_path in (inputs["publish_target"] / "versions").glob("*/release.json"):
            raw = manifest_path.read_bytes()
            staged = json.loads(raw)
            if staged["confirmation_id"] == newer["confirmation_id"]:
                break
        else:
            pytest.fail("Interrupted candidate is missing")
        del staged["states"][NODE]
        manifest_path.write_text(json.dumps(staged), encoding="utf-8")
        with pytest.raises(ExplorerInputError, match="Staged release differs"):
            publish(inputs, second)
        assert read_entries(inputs)[1]["local_release"]["confirmation_id"] == older["confirmation_id"]
        manifest_path.write_bytes(raw)
    result = publish(inputs, second)
    pointer, data = read_entries(inputs)
    if interrupt == "after-switch":
        assert result["status"] == "already-published"
        assert result["version"] == active["active"]
    assert pointer["active"] == result["version"]
    assert data["local_release"]["confirmation_id"] == newer["confirmation_id"]
    assert result["objects"][NODE]["submitted"] == {"result": "DEFERRED"}
    assert data["view_projection"]["node_index"]["worker-entry"]["review"]["result"] == "APPROVED"
    assert result["objects"][RELATIONSHIP]["result"] == "REJECTED"
    assert result["objects"][RELATIONSHIP]["approved_scope"] == []
    with pytest.raises(ExplorerInputError, match="Late confirmation"):
        publish(inputs, initial)

    root = inputs["publish_target"]
    assert rollback_local_release(root)["confirmation_id"] == older["confirmation_id"]
    assert read_entries(inputs)[1]["local_release"]["confirmation_id"] == older["confirmation_id"]
    assert len(list((root / "imports").glob("*/objects/*/decision.json"))) == 2
    with pytest.raises(ExplorerInputError, match="Late confirmation"):
        publish(inputs, second)


def test_recovered_publish_keeps_a_batch_activated_after_its_build(release_inputs):
    older_request, older = submit(release_inputs, {NODE: APPROVED})
    newer_request, newer = submit(release_inputs, {RELATIONSHIP: APPROVED}, edit_input=True)

    def interrupt_before_switch(phase, _):
        if phase == "before-switch":
            raise InterruptedError("built before the older batch was activated")

    with pytest.raises(ExplorerInputError, match="built before the older batch was activated"):
        publish(release_inputs, newer_request, fault_injector=interrupt_before_switch)
    publish(release_inputs, older_request)
    _, first = read_entries(release_inputs)
    original_node = first["node_review_projection"]["objects"][NODE]
    assert original_node["source"]["confirmation_id"] == older["confirmation_id"]

    resumed = publish(release_inputs, newer_request)
    _, both = read_entries(release_inputs)
    assert resumed["import_status"] == "already-imported"
    assert both["node_review_projection"]["objects"][NODE] == original_node
    relation = both["view_projection"]["relationship_index"]["relationship-under-review"]["review"]
    assert (relation["result"], relation["state"]) == ("APPROVED", "current")
    assert relation["source"]["confirmation_id"] == newer["confirmation_id"]
    assert relation["approved_scope"][0]["evidence_ids"]
    assert publish(release_inputs, newer_request)["status"] == "already-published"
    assert len(list((release_inputs["publish_target"] / "imports").glob("*/objects/*/decision.json"))) == 2


def test_rollback_recovers_when_the_active_site_is_corrupt(release_inputs):
    inputs = release_inputs
    initial, oldest = submit(inputs, {NODE: APPROVED})
    publish(inputs, initial)
    later, _ = submit(inputs, {RELATIONSHIP: APPROVED}, edit_input=True)
    newest = publish(inputs, later)

    root = inputs["publish_target"]
    broken = root / "versions" / newest["version"][:24] / "bundle/index.html"
    broken.write_text("<p>Interrupted disk write</p>", encoding="utf-8")
    assert rollback_local_release(root)["confirmation_id"] == oldest["confirmation_id"]
    assert read_entries(inputs)[1]["local_release"]["confirmation_id"] == oldest["confirmation_id"]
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


def archive_review(inputs, explorer, batch, decisions, archive, monkeypatch):
    historical = _freeze_fixture(batch, decisions)
    legacy = trusted_batch_review
    plan = legacy.prepare_comment_publication(
        batch, historical, repository="nnewlander/translate", issue_number=79, issue_id=6599421144,
    )
    github = FakeGitHubReviewPublisher()
    receipts = legacy.publish_review_comments(batch, historical, plan, github)
    candidate = legacy.prepare_anchor_confirmation(batch, historical, plan, receipts, github=github)
    second = legacy.confirm_anchor_batch(candidate, checklist=legacy.render_second_confirmation_checklist(candidate))
    digest = legacy.prepare_anchor_installation(candidate, second)["installation_sha256"]
    monkeypatch.setattr(
        review_trust, "PRODUCTION_BATCH_INSTALLATION_DIGESTS",
        review_trust.PRODUCTION_BATCH_INSTALLATION_DIGESTS | {digest},
    )
    legacy.install_anchor_batch(candidate, second)
    definitions = inputs["relationship_definitions"]
    (archive / "definitions").mkdir(parents=True)
    (archive / "definitions/relationship-definitions.json").write_text(json.dumps(definitions), encoding="utf-8")
    (archive / "definitions/node-definitions.json").write_text(json.dumps(inputs["node_definitions"]), encoding="utf-8")
    published = archive / "published"
    result = import_review_batch(
        explorer, batch, historical, inputs["node_definitions"], definitions, plan, receipts,
        legacy.host_anchor_installation_path(digest), published, assessed_at="2026-11-26T11:00:00Z",
    )
    assert result["status"] == "imported", result
    return read_published_review_batch(published)


@pytest.fixture
def historical_relationship(release_inputs, tmp_path, monkeypatch):
    inputs = release_inputs
    explorer = json.loads(inputs["build_data"].read_bytes())
    batch = prepare_owner_review_request(**inputs)["batch"]
    monkeypatch.setattr(review_trust, "HOST_REVIEW_STATE_DIRECTORY", tmp_path / "host")
    monkeypatch.setattr(review_trust, "PRODUCTION_BATCH_INSTALLATION_DIGESTS", frozenset())
    repository = inputs["repository"]
    with (repository / ".git/info/exclude").open("a", encoding="utf-8") as stream:
        stream.write("/architecture-explorer/reviews/\n")
    archive = repository / "architecture-explorer/reviews/legacy"
    records, policy = archive_review(inputs, explorer, batch, {
        NODE: {"result": "PENDING", "reason": "No Node decision"},
        RELATIONSHIP: {**APPROVED, "reason": "Evidence supports the handoff"},
    }, archive, monkeypatch)
    return explorer, batch, records[RELATIONSHIP], policy


def test_installed_batch_carries_only_the_bound_relationship_decision(
    release_inputs, historical_relationship, tmp_path,
):
    explorer, _, record, policy = historical_relationship
    definition, = validate_relationship_review_definitions(release_inputs["relationship_definitions"])
    explorer["source_facts"]["source_snapshot"]["revision"] = "3" * 40
    state_path = tmp_path / "cross-snapshot-state.json"
    updated = update_relationship_review_state(
        explorer, definition, record.decision, record.source, state_path,
        assessed_at="2026-11-26T12:00:00Z", trust_policy=policy,
    )
    assert updated["state"] == "current"

    inputs = record.decision["inputs"]
    changed = {**record.decision, "inputs": {**inputs, "candidate_evidence_sha256": "0" * 64}}
    state = evaluate_relationship_review_state(record.decision, state_path)
    with pytest.raises(ExplorerInputError, match="Decision differs from the installed batch"):
        project_relationship_reviews(
            explorer, [definition],
            {RELATIONSHIP: {"decision": changed, "source": record.source, "state": state}},
            trust_policy=policy,
        )


@pytest.mark.parametrize("problem", ["missing", "changed"])
def test_review_checklist_requires_the_selected_v6_state(
    release_inputs, historical_relationship, tmp_path, capsys, problem,
):
    from booktrans.architecture_explorer.owner_review import main as owner_review

    explorer, _, relationship, _ = historical_relationship
    directory = tmp_path / "v6"
    inputs = bind_v6_states(release_inputs, explorer, [
        (relationship, relationship.directory / "state.json"),
    ], directory)
    derived = next((directory / "state").rglob("state.json"))
    original = derived.read_bytes()
    repository = inputs["repository"]
    request_path = repository / "output/checklist.json"
    prepare = ["prepare", "--project-id", "translate", "--output", "output/checklist.json"]
    for key in ("repository", "review_data", "import_data", "build_data", "publish_target"):
        prepare.extend(["--" + key.replace("_", "-"), str(inputs[key])])
    for key in ("analysis", "node_definitions", "relationship_definitions"):
        path = tmp_path / f"{key}.json"
        path.write_text(json.dumps(inputs[key]), encoding="utf-8")
        prepare.extend(["--" + key.replace("_", "-"), str(path)])
    preview = ["preview", "--repository", str(repository), "--request", str(request_path)]
    diagnostic = "Required V6 derived State is unavailable" if problem == "missing" else "Bound Explorer data changed"

    def damage():
        if problem == "missing":
            derived.unlink()
        else:
            derived.write_bytes(original + b"\n")

    capsys.readouterr()
    damage()
    with pytest.raises(ExplorerInputError, match=diagnostic):
        owner_review(prepare)
    assert not request_path.exists()
    assert not capsys.readouterr().out

    derived.write_bytes(original)
    assert owner_review(prepare) == 0
    capsys.readouterr()
    damage()
    with pytest.raises(ExplorerInputError, match=diagnostic):
        owner_review(preview)
    assert not capsys.readouterr().out

    derived.write_bytes(original)
    assert owner_review(preview) == 0
    rendered = json.loads(capsys.readouterr().out)
    assert len(rendered["objects"]) == 2
    assert rendered["materials"]

    if problem == "missing":
        derived.unlink()
        decisions = tmp_path / "decisions.json"
        decisions.write_text(json.dumps({NODE: APPROVED}), encoding="utf-8")
        assert main([
            "submit", "--publish", "--repository", str(repository), "--request", str(request_path),
            "--request-sha256", rendered["request_sha256"], "--decisions", str(decisions),
            "--node-definitions", str(tmp_path / "node_definitions.json"),
            "--relationship-definitions", str(tmp_path / "relationship_definitions.json"),
        ]) == 1
        assert diagnostic in capsys.readouterr().err
        request = json.loads(request_path.read_bytes())
        slot = owner_review_confirmation_path(repository, request)
        confirmation = slot.read_bytes()
        assert not (inputs["publish_target"] / "active.js").exists()
        derived.write_bytes(original)
        assert publish(inputs, request)["confirmation_id"] == json.loads(confirmation)["confirmation_id"]
        assert slot.read_bytes() == confirmation


@pytest.mark.parametrize(
    ("bound_rejection", "state", "reason"),
    [
        (False, "unknown", "endpoint-rejection:worker-entry:rejection-basis-ambiguous"),
        (True, "needs-review", "endpoint-rejection:worker-entry:responsibility-invalidated"),
    ],
)
def test_local_node_rejection_reevaluates_independently_verified_relationship(
    release_inputs, historical_relationship, tmp_path, bound_rejection, state, reason,
):
    inputs = release_inputs
    definitions = inputs["relationship_definitions"]
    explorer, batch, item, policy = historical_relationship
    state_path = item.directory / "state.json"
    original = {path.name: path.read_bytes() for path in item.directory.iterdir()}
    projected = project_relationship_reviews(
        explorer, validate_relationship_review_definitions(definitions),
        {RELATIONSHIP: {
            "decision": item.decision, "source": item.source,
            "state": evaluate_relationship_review_state(item.decision, state_path),
        }},
        trust_policy=policy,
    )
    prior = projected["review_projection"]["objects"][RELATIONSHIP]
    assert (prior["result"], prior["state"]) == ("APPROVED", "current")
    for name in ("import_data", "review_data"):
        inputs[name].write_text(json.dumps(projected), encoding="utf-8")
    inputs = bind_v6_states(inputs, projected, [(item, state_path)], tmp_path / "v6")

    rejected = {"result": "REJECTED"}
    if bound_rejection:
        packet = batch["objects"][NODE]["packet"]
        responsibility = next(claim for claim in packet["claims"] if claim["kind"] == "RESPONSIBILITY")
        rejected["rejection_basis"] = {
            "schema": "architecture-explorer.rejection-basis.v1",
            "rejected_claims": [{
                "claim_sha256": review_source_sha256(responsibility),
                "reason_code": "UNSUPPORTED_CLAIM",
                "explanation": "Evidence does not support the reviewed responsibility.",
            }],
        }
    request, _ = submit(inputs, {NODE: rejected})
    publish(inputs, request)

    _, visible = read_entries(inputs)
    view = visible["view_projection"]
    assert view["node_index"]["worker-entry"]["review"]["result"] == "REJECTED"
    relation = view["relationship_index"]["relationship-under-review"]["review"]
    assert (relation["result"], relation["state"]) == ("APPROVED", state)
    assert relation["reasons"] == [reason]
    assert relation["approved_scope"] == prior["approved_scope"]
    assert relation["source"] == prior["source"]
    assert {path.name: path.read_bytes() for path in item.directory.iterdir()} == original


def test_local_releases_inherit_effective_historical_state_until_a_new_decision(
    release_inputs, historical_relationship, tmp_path, monkeypatch,
):
    inputs = release_inputs
    explorer, batch, relationship, relationship_policy = historical_relationship
    definition = validate_relationship_review_definitions(inputs["relationship_definitions"])
    original = {path.name: path.read_bytes() for path in relationship.directory.iterdir()}
    historical_material = {RELATIONSHIP: {
        "decision": relationship.decision, "source": relationship.source,
        "state": evaluate_relationship_review_state(relationship.decision, relationship.directory / "state.json"),
    }}
    definitions = validate_node_review_definitions(inputs["node_definitions"])
    records, node_policy = archive_review(inputs, explorer, batch, {
        NODE: {"result": "REJECTED", "reason": "Evidence does not support the Node"},
        RELATIONSHIP: {"result": "PENDING", "reason": "No new Relationship decision"},
    }, inputs["repository"] / "architecture-explorer/reviews/legacy-node", monkeypatch)
    node = records[NODE]
    prior_explorer = project_node_reviews(explorer, definitions, {NODE: {
        "decision": node.decision, "source": node.source,
        "state": evaluate_node_review_v2_state(node.decision, node.directory / "state.json"),
    }}, trust_policy=node_policy)
    prior = project_relationship_reviews(prior_explorer, definition, historical_material, trust_policy=relationship_policy)
    historical = prior["review_projection"]["objects"][RELATIONSHIP]
    assert historical["state"] == "unknown"
    for name in ("import_data", "review_data"):
        inputs[name].write_text(json.dumps(prior), encoding="utf-8")
    effective_state = tmp_path / "relationship-state.json"
    effective_state.write_bytes(original["state.json"])
    update_relationship_review_state(
        prior_explorer, definition[0], relationship.decision, relationship.source, effective_state,
        assessed_at="2026-11-26T12:00:00Z", trust_policy=relationship_policy,
    )
    inputs = bind_v6_states(inputs, prior, [
        (relationship, effective_state), (node, node.directory / "state.json"),
    ], tmp_path / "v6")

    first, _ = submit(inputs, {NODE: APPROVED})
    publish(inputs, first)
    _, published = read_entries(inputs)
    assert published["view_projection"]["node_index"]["worker-entry"]["review"]["result"] == "APPROVED"
    assert published["review_projection"]["objects"][RELATIONSHIP] == historical

    # The later V6 input has a fresh current projection from the original
    # archive. The already-published State for this Decision remains effective.
    later = project_relationship_reviews(explorer, definition, historical_material, trust_policy=relationship_policy)
    assert later["review_projection"]["objects"][RELATIONSHIP]["state"] == "current"
    later_inputs = dict(inputs)
    for name in ("import_data", "review_data"):
        path = inputs[name].with_name(f"later-{inputs[name].name}")
        path.write_text(json.dumps(later), encoding="utf-8")
        later_inputs[name] = path
    later_inputs = bind_v6_states(later_inputs, later, [(relationship, relationship.directory / "state.json")], tmp_path / "later-v6")
    followup, _ = submit(later_inputs, {RELATIONSHIP: {"result": "DEFERRED"}})
    publish(later_inputs, followup)
    assert read_entries(inputs)[1]["review_projection"]["objects"][RELATIONSHIP] == historical

    renewed, record = submit(later_inputs, {RELATIONSHIP: APPROVED}, edit_input=True)
    publish(later_inputs, renewed)
    _, published = read_entries(inputs)
    review = published["review_projection"]["objects"][RELATIONSHIP]
    assert (review["result"], review["state"]) == ("APPROVED", "current")
    assert review["source"]["confirmation_id"] == record["confirmation_id"]
    assert review["source"]["decision_id"] != relationship.decision["decision_id"]
    assert review["approved_scope"][0]["evidence_ids"] == historical["approved_scope"][0]["evidence_ids"]
    assert {path.name: path.read_bytes() for path in relationship.directory.iterdir()} == original


@pytest.mark.parametrize("state", ["needs-review", "unknown"])
def test_historical_assessments_survive_restored_sources_until_a_new_decision(
    release_inputs, historical_relationship, tmp_path, monkeypatch, state,
):
    inputs = release_inputs
    explorer, batch, _, _ = historical_relationship
    archived, policy = archive_review(inputs, explorer, batch, {
        NODE: {**APPROVED, "reason": "Evidence supports the responsibility"},
        RELATIONSHIP: {**APPROVED, "reason": "Evidence supports the handoff"},
    }, inputs["repository"] / "architecture-explorer/reviews/legacy-both", monkeypatch)
    rows = (
        (NODE, archived[NODE], validate_node_review_definitions(inputs["node_definitions"]),
         update_node_review_v2_state, evaluate_node_review_v2_state, project_node_reviews, "_node_review_scan_error"),
        (RELATIONSHIP, archived[RELATIONSHIP], validate_relationship_review_definitions(inputs["relationship_definitions"]),
         update_relationship_review_state, evaluate_relationship_review_state, project_relationship_reviews, "_relationship_review_scan_error"),
    )
    restored = effective = explorer
    expected_reason = "source-scan:missing" if state == "needs-review" else "source-scan:parse-failure"
    assessed = []
    for key, record, definitions, update, evaluate, project, error_field in rows:
        archive_state = record.directory / "state.json"
        state_path = tmp_path / (error_field + ".json")
        state_path.write_bytes(archive_state.read_bytes())
        update({**explorer, error_field: expected_reason.split(":")[1]},
               definitions[0], record.decision, record.source, state_path,
               assessed_at="2026-11-26T12:00:00Z", trust_policy=policy)
        assessed.append((record, state_path))
        material = {"decision": record.decision, "source": record.source}
        restored = project(restored, definitions, {key: {**material, "state": evaluate(record.decision, archive_state)}},
                           trust_policy=policy)
        effective = project(effective, definitions, {key: {**material, "state": evaluate(record.decision, state_path)}},
                            trust_policy=policy)

    def review(page, key):
        index, object_id = ("node_index", "worker-entry") if key == NODE else ("relationship_index", "relationship-under-review")
        return page["view_projection"][index][object_id]["review"]

    deferred = {key: {"result": "DEFERRED"} for key in (NODE, RELATIONSHIP)}
    historical = {}
    if state == "unknown":
        request, _ = submit(inputs, deferred)
        publish(inputs, request)
    for data in (effective, restored):
        for field in ("import_data", "review_data"):
            if data is restored:
                path = tmp_path / f"restored-{field}.json"
                inputs = {**inputs, field: path}
            inputs[field].write_text(json.dumps(data), encoding="utf-8")
        if data is effective:
            inputs = bind_v6_states(inputs, effective, assessed, tmp_path / "v6")
        else:
            inputs = bind_v6_states(inputs, restored, [
                (row[1], row[1].directory / "state.json") for row in rows
            ], tmp_path / "restored-v6")
        request, _ = submit(inputs, deferred)
        if data is effective and state == "unknown":
            provenance = tmp_path / "v6/provenance.json"
            pointer = inputs["publish_target"] / "active.js"
            previous_pointer = pointer.read_bytes()
            saved = provenance.read_bytes()
            provenance.unlink()
            with pytest.raises(ExplorerInputError, match="provenance"):
                publish(inputs, request)
            assert pointer.read_bytes() == previous_pointer
            provenance.write_bytes(saved)
            derived = next((tmp_path / "v6/state").rglob("state.json"))
            original_state = derived.read_bytes()
            derived.write_bytes(original_state + b"\n")
            with pytest.raises(ExplorerInputError, match="Bound Explorer data changed"):
                publish(inputs, request)
            assert pointer.read_bytes() == previous_pointer
            derived.write_bytes(original_state)

            def remove_state(phase, _):
                if phase == "before-switch":
                    derived.unlink()

            with pytest.raises(ExplorerInputError, match="switch failed"):
                publish(inputs, request, fault_injector=remove_state)
            assert pointer.read_bytes() == previous_pointer
            derived.write_bytes(original_state)
        publish(inputs, request)
        _, page = read_entries(inputs)
        for key in deferred:
            item = review(page, key)
            assert (item["result"], item["state"]) == ("APPROVED", state), key
            assert expected_reason in item["reasons"]
            if data is effective:
                historical[key] = item["approved_scope"]
            else:
                assert item["approved_scope"] == historical[key]

    renewed, _ = submit(inputs, {key: APPROVED for key in deferred}, edit_input=True)
    result = publish(inputs, renewed)
    for key, record, *_ in rows:
        assert result["objects"][key]["state"] == "current"
        assert result["states"][key]["decision_id"] != record.decision["decision_id"]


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
    assert read_entries(inputs)[1]["local_release"]["confirmation_id"] == record["confirmation_id"]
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
