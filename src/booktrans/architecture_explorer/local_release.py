"""Publish one locally confirmed Translate review batch to both offline entries."""

from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from shutil import copytree
import sys
import tempfile
from typing import Any

from .batch_import import FaultInjector, PublishedReview, read_published_review_batch
from .batch_review import prepare_batch_review
from .generator import PROJECT_INK_STYLESHEET, ExplorerInputError, validate_cli_output_path, write_site
from .local_import import import_local_reviews, read_local_reviews
from .node_review_definitions import project_node_reviews, validate_node_review_definitions
from .node_review_v2_continuity import evaluate_node_review_v2_state, update_node_review_v2_state
from .owner_review import (
    bind_release_build,
    check_owner_review_request,
    owner_review_confirmation_path,
    owner_review_release_directory,
    owner_release_confirmation,
    read_owner_review_confirmation,
    read_v6_state,
    submit_owner_review_confirmation,
    v6_state_bindings,
)
from .relationship_review import (
    assess_relationship_review_continuity,
    evaluate_relationship_review_state,
    project_relationship_reviews,
    stable_review_object_key,
    update_relationship_review_state,
    validate_relationship_review_definitions,
)
from .review_artifacts import local_publication_lock, read_bound_bytes, write_review_artifact
from .review_artifacts import local_review_path as _local_path
from .review_source import review_source_sha256
from .review_trust import ReviewTrustPolicy
from .v5 import build_projected_bundle
from .view_projection import apply_view_projection


_REVIEW_PROJECTIONS = ("node_review_projection", "review_projection")
_ENTRIES = {
    "standalone": "standalone/index.html",
    "bundle": "bundle/index.html",
}


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise ExplorerInputError(f"Expected a JSON object at {path}")
    return value


def _load_bound_data(binding: dict[str, str]) -> dict[str, Any]:
    return json.loads(read_bound_bytes(binding))


def _atomic_text(path: Path, text: str) -> None:
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        staging = Path(file.name)
        try:
            file.write(text.encode("utf-8"))
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            file.close()
            staging.unlink(missing_ok=True)
            raise
    try:
        os.replace(staging, path)
    finally:
        staging.unlink(missing_ok=True)


def _entry_html(relative: str) -> str:
    return (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        '<title>Architecture Explorer</title><p>找不到本地有效发布版本。</p>'
        '<script src="../active.js"></script><script>'
        'if (/^[0-9a-f]{64}$/.test(window.explorerRelease?.active || "")) {'
        f'location.replace("../versions/" + window.explorerRelease.active.slice(0, 24) + "/{relative}");'
        '}</script></html>\n'
    )


def _install_entries(root: Path) -> None:
    for name, relative in _ENTRIES.items():
        path = _local_path(root, f"{name}/index.html")
        path.parent.mkdir(exist_ok=True)
        expected = _entry_html(relative)
        if path.exists() and path.read_text(encoding="utf-8") != expected:
            raise ExplorerInputError(f"Unexpected existing offline entry: {path}")
        if not path.exists():
            _atomic_text(path, expected)


def _version_directory(root: Path, version: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{64}", version):
        raise ExplorerInputError("Invalid release version")
    return _local_path(root, f"versions/{version[:24]}")


def _current(root: Path) -> dict[str, Any] | None:
    try:
        text = _local_path(root, "active.js").read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    prefix, suffix = "window.explorerRelease = ", ";\n"
    if not text.startswith(prefix) or not text.endswith(suffix):
        raise ExplorerInputError("Unreadable active release")
    value = json.loads(text[len(prefix):-len(suffix)])
    if set(value) != {"active", "previous", "latest", "submitted_at"}:
        raise ExplorerInputError("Invalid active release")
    for key in ("active", "previous", "latest"):
        if key != "previous" or value[key] is not None:
            _version_directory(root, value[key])
    if datetime.fromisoformat(value["submitted_at"]).utcoffset() is None:
        raise ExplorerInputError("Invalid submission time")
    return value


def _switch(root: Path, active: dict[str, Any]) -> None:
    _atomic_text(root / "active.js", f"window.explorerRelease = {json.dumps(active, sort_keys=True)};\n")


def _page(directory: Path) -> dict[str, Any]:
    index = (directory / "index.html").read_text(encoding="utf-8")
    for asset in ("explorer-data.js", "app.js", "t4-state.js", "styles.css", "project-ink.css"):
        if f'"{asset}"' not in index or not (directory / asset).is_file():
            raise ExplorerInputError(f"Incomplete Explorer page at {directory}: {asset}")
    embedded = (directory / "explorer-data.js").read_text(encoding="utf-8")
    prefix, suffix = "window.ARCHITECTURE_EXPLORER_DATA = ", ";\n"
    if not embedded.startswith(prefix) or not embedded.endswith(suffix):
        raise ExplorerInputError(f"Unreadable offline page data at {directory}")
    data = json.loads(embedded[len(prefix):-len(suffix)])
    if _json(directory / "explorer-data.json") != data:
        raise ExplorerInputError(f"JSON and rendered Explorer input disagree at {directory}")
    return data


def _review_readback(
    data: dict[str, Any], request: dict[str, Any], record: dict[str, Any], snapshot: dict[str, str],
) -> dict[str, Any]:
    confirmation_id = record["confirmation_id"]
    expected_release = {
        "project_id": request["project_id"],
        "confirmation_id": confirmation_id,
        "source": snapshot,
    }
    if (data.get("local_release") != expected_release
            or data.get("project", {}).get("id") != request["project_id"]
            or data["source_facts"]["source_snapshot"]["revision"] != snapshot["revision"]
            or data["source_facts"]["deterministic_facts_sha256"] != snapshot["source_facts_sha256"]):
        raise ExplorerInputError("Page does not show the authorized release and source")
    view = data["view_projection"]
    result = {}
    for key, item in request["batch"]["objects"].items():
        kind, object_id = key.split("::", 1)
        node = kind == "candidate-node"
        target = view["node_index" if node else "relationship_index"][object_id]
        selected = record["decisions"].get(key)
        if selected is None or selected["result"] == "DEFERRED":
            # An omitted/deferred result leaves any applicable prior review in place.
            result[key] = {"submitted": selected, "effective": target["review"]}
            continue
        packet = item["packet"]
        review = target["review"]
        detail = target["review_detail"] if node else review
        source = detail["source"]
        if (
            review["result"] != selected["result"]
            or source["status"] != "local-human-confirmation"
            or source["confirmation_id"] != confirmation_id
            or source["packet_sha256"] != packet["packet_sha256"]
            or any(source.get(field) != selected.get(field) for field in ("scope", "reason"))
        ):
            raise ExplorerInputError(f"Readback differs from the local confirmation: {key}")
        approved = selected["result"] == "APPROVED"
        evidence = next(claim["value"] for claim in packet["claims"] if claim["kind"] == "CANDIDATE_EVIDENCE")
        ids = [item["evidence_id"] for item in evidence]
        if any(evidence_id not in view["evidence_index"] for evidence_id in ids):
            raise ExplorerInputError(f"Page is missing reviewed Evidence: {key}")
        if node:
            decision = detail["decision"]
            if any(decision[field] != packet[field] for field in ("reviewed_source_snapshot", "inputs", "claims")):
                raise ExplorerInputError(f"Node Decision differs from the reviewed Packet: {key}")
            expected_scope = [{"legacy_claim_kind": claim["kind"]} for claim in packet["claims"]] if approved else []
        else:
            expected_scope = [{
                "object_key": packet["object_key"],
                "reviewed_source_snapshot": packet["reviewed_source_snapshot"],
                "claims_sha256": packet["inputs"]["claims_sha256"],
                "evidence_ids": ids,
                "decision_id": source["decision_id"],
            }] if approved else []
        if review["approved_scope"] != expected_scope:
            raise ExplorerInputError(f"Page changed the approved scope: {key}")
        result[key] = {
            "result": review["result"],
            "state": review["state"],
            "source": source,
            "reviewed_source_snapshot": packet["reviewed_source_snapshot"],
            "approved_scope": expected_scope,
            "evidence_ids": ids,
        }
    return result


def _pairs(
    directory: Path, request: dict[str, Any], record: dict[str, Any], origins: dict[str, str],
    snapshot: dict[str, str],
) -> dict[str, Any]:
    selector = (directory / "bundle/index.html").read_text(encoding="utf-8")
    if not all(f'href="{project}/index.html"' in selector for project in ("translate", "itsdangerous")):
        raise ExplorerInputError("Default bundle selector is incomplete")
    other = _page(directory / "bundle/itsdangerous")
    if other.get("project", {}).get("id") != "itsdangerous" or not other["project_page"]["candidate_only"]:
        raise ExplorerInputError("Default bundle project isolation failed")
    standalone, bundled = (
        _page(directory / relative) for relative in ("standalone", "bundle/translate")
    )
    for field in ("review_projection", "node_review_projection", "source_facts"):
        if standalone.get(field) != bundled.get(field):
            raise ExplorerInputError(f"Offline entry disagreement: {field}")
    first_view = standalone["view_projection"]
    second_view = bundled["view_projection"]
    for key, relation in standalone.get("review_projection", {}).get("objects", {}).items():
        object_id = relation["object_key"]["object_id"]
        if (first_view["relationship_index"][object_id]["review"]
                != second_view["relationship_index"][object_id]["review"]):
            raise ExplorerInputError(f"Offline entry rendered review disagrees for {key}")
        if relation["state"] != "current":
            continue
        for scope in relation["approved_scope"]:
            for evidence_id in scope["evidence_ids"]:
                evidence = first_view["evidence_index"].get(evidence_id)
                if evidence is None or second_view["evidence_index"].get(evidence_id) != evidence:
                    raise ExplorerInputError(f"Offline entry Evidence disagrees for {key}: {evidence_id}")
    projected_origins = {
        key: item["source"]["confirmation_id"]
        for field in _REVIEW_PROJECTIONS
        for key, item in standalone.get(field, {}).get("objects", {}).items()
        if item.get("source", {}).get("status") == "local-human-confirmation"
    }
    if projected_origins != origins:
        raise ExplorerInputError("Offline release includes a local Decision outside its verified origins")
    first = _review_readback(standalone, request, record, snapshot)
    if first != _review_readback(bundled, request, record, snapshot):
        raise ExplorerInputError("Offline entry review results disagree")
    return first


def _files(directory: Path) -> dict[str, str]:
    return {
        path.relative_to(directory).as_posix(): sha256(path.read_bytes()).hexdigest()
        for subdir in _ENTRIES
        for path in sorted((directory / subdir).rglob("*"))
        if path.is_file()
    }


def _release_version(confirmation_id: str, basis: dict[str, str] | None) -> str:
    return review_source_sha256({"confirmation_id": confirmation_id, "basis": basis})


def _release_manifest(root: Path, version: str) -> dict[str, Any]:
    return _bound_release_manifest(_version_directory(root, version), version)


def _bound_release_manifest(directory: Path, version: str) -> dict[str, Any]:
    manifest = _json(_local_path(directory, "release.json"))
    confirmation_id = manifest["confirmation_id"]
    if "publish_target" in manifest:
        identity = review_source_sha256(manifest)
    else:
        identity = _release_version(confirmation_id, manifest["basis"]) if "basis" in manifest else confirmation_id
    if identity != version or manifest["project_id"] != "translate":
        raise ExplorerInputError("Release manifest has a different version or project identity")
    return {**manifest, "version": version}


def _verify_version(root: Path, version: str) -> dict[str, Any]:
    directory = _version_directory(root, version)
    manifest = _release_manifest(root, version)
    if _files(directory) != manifest["files"]:
        raise ExplorerInputError(f"Offline release differs from its validated build: {version}")
    return manifest


def _install_version(root: Path, staging: Path, version: str) -> None:
    destination = _version_directory(root, version)
    if not destination.exists():
        staging.rename(destination)
    try:
        _verify_version(root, version)
    except ExplorerInputError as error:
        raise ExplorerInputError(f"Staged release differs from its version: {error}") from error


def _verify_entries(root: Path) -> None:
    for name, relative in _ENTRIES.items():
        path = _local_path(root, f"{name}/index.html")
        if path.read_text(encoding="utf-8") != _entry_html(relative):
            raise ExplorerInputError(f"Unexpected offline entry: {path}")


def _read_active(root: Path, version: str) -> dict[str, Any]:
    _verify_entries(root)
    pointer = _current(root)
    if pointer is None or pointer["active"] != version:
        raise ExplorerInputError("Both fixed entries must select the expected release")
    return _verify_version(root, version)


def _activate(
    root: Path, version: str, current: dict[str, Any] | None, submitted_at: str,
) -> None:
    _install_entries(root)
    _verify_version(root, version)
    if _current(root) != current:
        raise ExplorerInputError("Effective release changed before switching")
    _switch(root, {
        "active": version,
        "latest": version,
        "previous": current["active"] if current else None,
        "submitted_at": submitted_at,
    })


def _publication_failure(root: Path | None, stage: str, error: Exception) -> ExplorerInputError:
    effective = "unavailable"
    if root is not None:
        try:
            pointer = _current(root)
            effective = pointer["active"] if pointer else "none"
        except (ExplorerInputError, OSError, ValueError, KeyError, TypeError):
            effective = "unreadable"
    return ExplorerInputError(f"{stage} failed (effective release {effective}): {error}")


def _release_root(repository: Path, isolated_release: Path | None) -> Path:
    root = owner_review_release_directory(repository, "translate")
    if isolated_release is None:
        return root
    isolated = validate_cli_output_path(repository, isolated_release, directory=True)
    if isolated.is_relative_to(root) or root.is_relative_to(isolated):
        raise ExplorerInputError("Isolated release overlaps the formal release")
    return isolated


def publish_release_candidate(
    repository: Path, candidate: Path, version: str, *,
    submit: bool = False, isolated_release: Path | None = None,
    fault_injector: FaultInjector | None = None,
) -> dict[str, Any]:
    """Activate the prepared release using its local Owner authorization."""
    root = _release_root(repository, isolated_release)
    candidate = validate_cli_output_path(repository, candidate, directory=True, inputs=(root,))
    proposed = _bound_release_manifest(candidate, version)
    if proposed.get("publish_target") != str(root) or "refresh_build" not in proposed:
        raise ExplorerInputError("Prepared release does not match the selected publication target")
    if (set(path.name for path in candidate.iterdir()) != {*_ENTRIES, "release.json"}
            or _files(candidate) != proposed["files"]):
        raise ExplorerInputError("Prepared release files differ from the selected version")
    with local_publication_lock(_local_path(root, ".publish.lock")):
        current = _current(root)
        already_published = current is not None and current["active"] == version
        if already_published:
            approval = owner_release_confirmation(repository, version, root)
        else:
            if current is None or any(current[key] != proposed["basis"][key] for key in ("active", "latest")):
                raise ExplorerInputError("Prepared release basis is no longer active")
            _read_active(root, current["active"])
            approval = owner_release_confirmation(repository, version, root, submit=submit)
            with tempfile.TemporaryDirectory(prefix=".build-", dir=root / "versions") as tmp:
                staging = copytree(candidate, Path(tmp) / "site")
                _bound_release_manifest(staging, version)
                if _files(staging) != proposed["files"]:
                    raise ExplorerInputError("Prepared release files differ from the selected version")
                _install_version(root, staging, version)
            _activate(root, version, current, proposed["submitted_at"])
        try:
            if not already_published and fault_injector is not None:
                fault_injector("after-switch", None)
            manifest = _read_active(root, version)
        except Exception as error:
            raise _publication_failure(root, "readback", error) from error
        status = "already-published" if already_published else "published"
        return {"status": status, "import_status": "already-imported",
                "authorization_id": approval["confirmation_id"], **manifest}


def _definitions(
    nodes: dict[str, Any] | None, relationships: dict[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    return {
        stable_review_object_key(item["object_key"]): item
        for document, validate in (
            (nodes, validate_node_review_definitions),
            (relationships, validate_relationship_review_definitions),
        )
        if document is not None
        for item in validate(document)
    }


def _historical_reviews(
    repository: Path, source: dict[str, str], build: dict[str, str], provenance: dict[str, Any],
) -> tuple[dict[str, tuple[PublishedReview, ReviewTrustPolicy, dict[str, Any]]], dict[str, dict[str, str]]]:
    snapshot = {key: value for key, value in source.items() if key != "tree"}
    verified = {}
    batches = {}
    bindings = v6_state_bindings(build, provenance)
    for key, selection in provenance["review_state"].items():
        batch = selection["batch"]
        if batch not in batches:
            batches[batch] = read_published_review_batch(repository / "architecture-explorer/reviews" / batch / "published")
        records, policy = batches[batch]
        item = records.get(key)
        if item is None:
            raise ExplorerInputError(f"Historical Decision is missing from its V6 archive: {key}")
        state = json.loads(read_v6_state(key, bindings[key]))
        if (
            not _matches_decision(state, item.decision)
            or state["evaluated_source_snapshot"] != snapshot
            or any(state[field] != selection[field] for field in ("state", "continuity"))
        ):
            raise ExplorerInputError(f"V6 derived State differs from its bound assessment: {key}")
        verified[key] = item, policy, state
    return verified, bindings


def _include_historical_reviews(
    selected: dict[str, tuple[PublishedReview, ReviewTrustPolicy, dict[str, Any]]],
    definitions: dict[str, Any],
    materials: dict[str, dict[str, Any]],
    policy: ReviewTrustPolicy,
    prior_states: dict[str, Any],
) -> ReviewTrustPolicy:
    anchors = list(policy.anchors)
    by_archive = {}
    for key, (item, historical_policy, state) in selected.items():
        if key in materials:
            continue
        archive = item.directory.parents[2]
        is_node = key.startswith("candidate-node::")
        kind = "node" if is_node else "relationship"
        path = archive / f"definitions/{kind}-definitions.json"
        if path not in by_archive:
            document = _json(path)
            by_archive[path] = _definitions(document, None) if is_node else _definitions(None, document)
        definition = by_archive[path].get(key)
        if definition is None or review_source_sha256(definition) != item.decision["inputs"]["definition_sha256"]:
            raise ExplorerInputError(f"Historical Definition differs from the reviewed Packet: {key}")
        definitions[key] = definition
        materials[key] = {"decision": item.decision, "source": item.source}
        if not _matches_decision(prior_states.get(key), item.decision):
            prior_states[key] = state
        anchors.extend(historical_policy.anchors)
    return ReviewTrustPolicy(tuple(dict.fromkeys(anchors)), policy.local_decisions)


def _archive_path(root: Path, kind: str, version: str) -> Path:
    _version_directory(root, version)  # Validate the full identity before using its prefix.
    return _local_path(root, f"{kind}/{version[:24]}" + (".json" if kind == "definitions" else ""))


def _decision_origins(manifest: dict[str, Any]) -> dict[str, str]:
    origins = manifest.get("decision_origins")
    if origins is None:
        # Initial candidate builds recorded each new Decision in the readback.
        origins = {
            key: item["source"]["confirmation_id"] for key, item in manifest["objects"].items()
            if item.get("source", {}).get("status") == "local-human-confirmation"
        }
    return origins


def _previous_reviews(
    root: Path, manifest: dict[str, Any], data: dict[str, Any], replaced: set[str],
) -> tuple[dict[str, Any], dict[str, Any], ReviewTrustPolicy]:
    indices = apply_view_projection(data)["view_projection"]
    selected: dict[str, list[str]] = {}
    for key, origin in _decision_origins(manifest).items():
        kind, object_id = key.split("::", 1)
        index = "node_index" if kind == "candidate-node" else "relationship_index"
        if key not in replaced and object_id in indices[index]:
            selected.setdefault(origin, []).append(key)
    definitions, materials = {}, {}
    digests = set()
    for origin, keys in selected.items():
        directory = _archive_path(root, "imports", origin)
        record = _json(_local_path(directory, "confirmation.json"))
        if record["confirmation_id"] != origin or record["request"]["project_id"] != "translate":
            raise ExplorerInputError("Previous local confirmation has a different release or project identity")
        archived, policy = read_local_reviews(directory, record)
        bound_definitions = _json(_archive_path(root, "definitions", origin))
        for key in keys:
            material = archived[key]
            definition = bound_definitions[key]
            if review_source_sha256(definition) != material["decision"]["inputs"]["definition_sha256"]:
                raise ExplorerInputError(f"Archived Definition differs from the reviewed Packet: {key}")
            definitions[key] = definition
            materials[key] = material
        digests.update(policy.local_decisions)
    return definitions, materials, ReviewTrustPolicy(local_decisions=frozenset(digests))


def _matches_decision(state: dict[str, Any] | None, decision: dict[str, Any]) -> bool:
    return state is not None and all(state.get(field) == decision[field] for field in ("object_key", "decision_id"))


def _p0_relationship_audit(repository: Path, root: Path, version: str) -> tuple[dict[str, Any], str] | None:
    """Use the recorded proof only for the exact P0 release it examined."""
    raw = (repository / "architecture-explorer/reviews/p0-relationship-continuity.json").read_bytes()
    audit = json.loads(raw)
    if audit["basis_release"] != version:
        return None
    manifest = _local_path(_version_directory(root, version), "release.json")
    if sha256(manifest.read_bytes()).hexdigest() != audit["basis_manifest_sha256"]:
        raise ExplorerInputError("P0 release manifest differs from the Relationship audit")
    return audit["relationships"], sha256(raw).hexdigest()


def _project(
    data: dict[str, Any],
    definitions: dict[str, Any],
    materials: dict[str, dict[str, Any]],
    policy: ReviewTrustPolicy,
    prior_states: dict[str, Any],
    state_directory: Path,
    assessed_at: str,
    audit: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    states = {}
    corrected = []
    for project, update, evaluate, is_node in (
        (project_node_reviews, update_node_review_v2_state,
         evaluate_node_review_v2_state, True),
        (project_relationship_reviews, update_relationship_review_state,
         evaluate_relationship_review_state, False),
    ):
        group = {key: value for key, value in definitions.items() if key.startswith("candidate-node::") == is_node}
        if not group:
            continue
        selected = {}
        for key in group.keys() & materials.keys():
            material = materials[key]
            decision, source = material["decision"], material["source"]
            path = state_directory / f"{review_source_sha256(decision)[:24]}.json"
            prior = prior_states.get(key)
            evidence = audit.get(key)
            if (
                not is_node and evidence is not None
                and evidence["disposition"] == "correct-snapshot-false-positive"
                and _matches_decision(prior, decision)
                and review_source_sha256(prior) == evidence["p0_state_sha256"]
                and review_source_sha256(decision) == evidence["decision_sha256"]
                and review_source_sha256(source) == evidence["source_sha256"]
                and assess_relationship_review_continuity(
                    data, group[key], decision, source, trust_policy=policy,
                )["status"] == "current"
            ):
                corrected.append(key)
            elif _matches_decision(prior, decision):
                write_review_artifact(path, prior)
            states[key] = update(
                data, group[key], decision, source, path, assessed_at=assessed_at, trust_policy=policy,
            )
            selected[key] = {**material, "state": evaluate(decision, path)}
        data = project(data, list(group.values()), selected, trust_policy=policy)
    return data, states, sorted(corrected)


def publish_local_reviews(
    *,
    repository: Path,
    request: dict[str, Any] | None,
    node_definitions: dict[str, Any] | None,
    relationship_definitions: dict[str, Any] | None,
    fault_injector: FaultInjector | None = None,
    prepare_refresh: tuple[Path, Path] | None = None,
    isolated_release: Path | None = None,
) -> dict[str, Any]:
    """Publish a confirmed batch or prepare a refresh for separate publication authorization."""
    stage = "confirmation"
    root = None
    try:
        if prepare_refresh is None and isolated_release is not None:
            raise ExplorerInputError("An isolated release requires refresh preparation")
        if prepare_refresh is not None and request is not None:
            raise ExplorerInputError("Refresh preparation uses the active release archive")
        repository = repository.resolve()
        formal = owner_review_release_directory(repository, "translate")
        root = _release_root(repository, isolated_release) if isolated_release is not None else formal
        current = None
        if prepare_refresh is not None:
            build_path, requested_output = prepare_refresh
            candidate = validate_cli_output_path(repository, requested_output, directory=True, inputs=(root, build_path))
            if candidate.exists():
                raise ExplorerInputError("Prepare requires a fresh release candidate directory")
            current = _current(root)
            if current is None or current["active"] != current["latest"]:
                raise ExplorerInputError("Refresh requires the active, latest confirmed release")
            active = _read_active(root, current["active"])
            request = _json(_archive_path(root, "imports", active["confirmation_id"]) / "confirmation.json")["request"]
        if request is None or request["project_id"] != "translate":
            raise ExplorerInputError("The release consumer requires the translate project")
        expected = request
        slot = owner_review_confirmation_path(repository, expected)
        record = read_owner_review_confirmation(slot, expected)
        confirmation_id = record["confirmation_id"]
        submitted_at = datetime.fromisoformat(record["submitted_at"])
        if Path(expected["publish_target"]) != formal:
            raise ExplorerInputError("Original confirmation has a different publication target")
        stage = "publication-lock"
        lock = (nullcontext() if prepare_refresh is not None
                else local_publication_lock(_local_path(root, ".publish.lock")))
        with lock:
            stage = "confirmation"
            if prepare_refresh is None:
                source, build = expected["source"], expected["build_data"]
                provenance = check_owner_review_request(repository, expected)
            else:
                source, build, provenance = bind_release_build(repository, build_path)
                if Path(build["path"]).is_relative_to(root):
                    raise ExplorerInputError("Refresh build overlaps the publication target")
            if read_owner_review_confirmation(slot, expected) != record:
                raise ExplorerInputError("Local confirmation changed before import")
            if prepare_refresh is None:
                current = _current(root)
                if current is not None:
                    active = _read_active(root, current["active"])
                    if active["confirmation_id"] == confirmation_id:
                        stage = "readback"
                        version = active["version"]
                        read_local_reviews(_archive_path(root, "imports", confirmation_id), record)
                        published_source = active["source"] if "refresh_build" in active else source
                        if active["source"] != published_source:
                            raise ExplorerInputError("Published source differs from the confirmed release source")
                        readback = _pairs(_version_directory(root, version), expected, record,
                                          _decision_origins(active), published_source)
                        return {"status": "already-published", **active, "objects": readback}
                    if submitted_at <= datetime.fromisoformat(current["submitted_at"]):
                        raise ExplorerInputError("Late confirmation cannot replace the effective release")

            stage = "build-input"
            if provenance is None:
                raise ExplorerInputError("A complete V6 build is required for publication")
            history, state_bindings = _historical_reviews(repository, source, build, provenance)

            stage = "import"
            imports = _archive_path(root, "imports", confirmation_id)
            if prepare_refresh is None:
                import_data = _load_bound_data(expected["import_data"])
                import_data = {key: value for key, value in import_data.items() if key not in _REVIEW_PROJECTIONS}
                imported, materials, policy = import_local_reviews(
                    path=slot, expected_request=expected, explorer=import_data,
                    node_definitions=node_definitions, relationship_definitions=relationship_definitions,
                    directory=imports, fault_injector=fault_injector,
                )
                definitions = _definitions(node_definitions, relationship_definitions)
                archive = _archive_path(root, "definitions", confirmation_id)
                archive.parent.mkdir(exist_ok=True)
                write_review_artifact(archive, definitions)
                import_status = imported["status"]
            else:
                read_local_reviews(imports, record)
                definitions, materials, policy = {}, {}, ReviewTrustPolicy()

            stage = "build"
            # The active version anchors the switch. The latest version also
            # supplies selected Decisions after a rollback.
            basis = {key: current[key] for key in ("active", "latest")} if current else None
            refresh = {"refresh_build": build} if prepare_refresh is not None else {}
            correction_audit = None
            if prepare_refresh is not None:
                correction_audit = _p0_relationship_audit(repository, root, current["active"])
                if correction_audit is not None:
                    basis["relationship_audit_sha256"] = correction_audit[1]
            data = _load_bound_data(build)
            excluded = {*_REVIEW_PROJECTIONS, "view_projection", "view_projection_content_sha256"}
            data = {key: value for key, value in data.items() if key not in excluded}
            prior_states = {}
            if current is not None:
                previous = _release_manifest(root, current["latest"])
                prior_definitions, prior_materials, prior_policy = _previous_reviews(
                    root, previous, data, set(materials),
                )
                definitions = {**definitions, **prior_definitions}
                materials = {**prior_materials, **materials}
                policy = ReviewTrustPolicy(local_decisions=policy.local_decisions | prior_policy.local_decisions)
                prior_states = dict(previous.get("states", {}))
            policy = _include_historical_reviews(
                history, definitions, materials, policy, prior_states,
            )
            origins = {
                key: material["source"]["confirmation_id"] for key, material in materials.items()
                if material["source"].get("kind") == "local-human-confirmation"
            }
            assessed_at = provenance["assessed_at"] if prepare_refresh is not None else record["submitted_at"]
            build_parent = candidate.parent if prepare_refresh is not None else root / "versions"
            build_parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix=".build-", dir=build_parent) as tmp:
                data, states, corrected = _project(
                    data, definitions, materials, policy, prior_states, Path(tmp), assessed_at,
                    correction_audit[0] if correction_audit is not None else {},
                )
                staging = Path(tmp) / "site"
                data["project"] = {"id": "translate", "name": "Translate"}
                data["local_release"] = {
                    "project_id": "translate", "confirmation_id": confirmation_id, "source": source,
                }
                assets = repository / "architecture-explorer/web"
                if not (assets / PROJECT_INK_STYLESHEET).is_file():
                    raise ExplorerInputError("Release checkout is missing its project stylesheet")
                write_site(data, staging / "standalone", assets)
                if fault_injector is not None:
                    fault_injector("before-bundle", None)
                build_projected_bundle(staging / "bundle", assets, data)
                manifest = {
                    "confirmation_id": confirmation_id,
                    "basis": basis,
                    "submitted_at": record["submitted_at"],
                    "project_id": "translate",
                    "publish_target": str(root),
                    "source": source,
                    "build_data_sha256": build["sha256"],
                    "import_directory": str(imports),
                    "objects": _pairs(staging, expected, record, origins, source),
                    "states": states,
                    "decision_origins": origins,
                    "files": _files(staging),
                    "corrected_relationships": corrected,
                    **refresh,
                }
                version = review_source_sha256(manifest)
                write_review_artifact(staging / "release.json", manifest)
                if prepare_refresh is None:
                    _install_version(root, staging, version)
                    stage = "switch"
                    if fault_injector is not None:
                        fault_injector("before-switch", None)
                    check_owner_review_request(repository, expected)
                elif bind_release_build(repository, build_path) != (source, build, provenance):
                    raise ExplorerInputError("Refresh build changed during preparation")
                for key, binding in state_bindings.items():
                    read_v6_state(key, binding)
                if read_owner_review_confirmation(slot, expected) != record:
                    raise ExplorerInputError("Local confirmation changed during preparation")
                if prepare_refresh is not None:
                    if _current(root) != current:
                        raise ExplorerInputError("Effective release changed during preparation")
                    staging.rename(candidate)
                    return {"status": "prepared", "candidate": str(candidate), "version": version, **manifest}

            stage = "switch"
            _activate(root, version, current, record["submitted_at"])
            stage = "readback"
            if fault_injector is not None:
                fault_injector("after-switch", None)
            manifest = _read_active(root, version)
            readback = _pairs(_version_directory(root, version), expected, record, _decision_origins(manifest), source)
            return {"status": "published", "import_status": import_status, **manifest, "objects": readback}
    except Exception as error:
        raise _publication_failure(root, stage, error) from error


def rollback_local_release(root: Path) -> dict[str, Any]:
    """Restore the previous complete version and keep the submission high-water mark."""
    with local_publication_lock(_local_path(root, ".publish.lock")):
        current = _current(root)
        if current is None or current["previous"] is None:
            raise ExplorerInputError("There is no previous complete version")
        previous = current["previous"]
        _verify_entries(root)
        _verify_version(root, previous)
        _switch(root, {**current, "active": previous, "previous": None})
        return _read_active(root, previous)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("publish", "submit"):
        options = commands.add_parser(command)
        options.add_argument("--repository", type=Path, required=True)
        selection = options.add_mutually_exclusive_group(required=True)
        selection.add_argument("--request", type=Path)
        selection.add_argument("--candidate", type=Path)
        options.add_argument("--candidate-version")
        options.add_argument("--node-definitions", type=Path)
        options.add_argument("--relationship-definitions", type=Path)
        if command == "submit":
            options.add_argument("--request-sha256")
            options.add_argument("--decisions", type=Path)
            options.add_argument("--publish", action="store_true", required=True)
    prepare = commands.add_parser("prepare-refresh")
    prepare.add_argument("--repository", type=Path, required=True)
    prepare.add_argument("--build-data", type=Path, required=True)
    prepare.add_argument("--output", type=Path, required=True)
    rollback = commands.add_parser("rollback")
    rollback.add_argument("--repository", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "rollback":
            root = owner_review_release_directory(args.repository, "translate")
            report = rollback_local_release(root)
        elif args.command == "prepare-refresh":
            report = publish_local_reviews(
                repository=args.repository, request=None, node_definitions=None, relationship_definitions=None,
                prepare_refresh=(args.build_data, args.output),
            )
        elif args.candidate is not None:
            if args.candidate_version is None or args.node_definitions or args.relationship_definitions:
                raise ExplorerInputError("Select a prepared release with its exact version")
            if args.command == "submit" and (args.request_sha256 or args.decisions):
                raise ExplorerInputError("Prepared release authorization takes no review decisions")
            report = publish_release_candidate(
                args.repository, args.candidate, args.candidate_version, submit=args.command == "submit",
            )
        else:
            if args.candidate_version is not None:
                raise ExplorerInputError("A candidate version requires a prepared release")
            request = _json(args.request)
            nodes = _json(args.node_definitions) if args.node_definitions else None
            relationships = _json(args.relationship_definitions) if args.relationship_definitions else None
            if args.command == "submit":
                if args.request_sha256 is None or args.decisions is None:
                    raise ExplorerInputError("Review submission requires the displayed request digest and decisions")
                if request["project_id"] != "translate" or args.request_sha256 != request["request_sha256"]:
                    raise ExplorerInputError("Request no longer matches the displayed Translate batch")
                if "provenance_sha256" not in request["build_data"]:
                    raise ExplorerInputError("A complete V6 build is required for publication")
                batch = prepare_batch_review(
                    _load_bound_data(request["review_data"]), nodes, relationships,
                    {key: item["analysis"] for key, item in request["batch"]["objects"].items()},
                )
                if batch != request["batch"]:
                    raise ExplorerInputError("Actual definitions differ from the displayed request")
                decisions = _json(args.decisions)
                for decision in decisions.values():
                    if isinstance(decision, dict) and decision.get("result") == "APPROVED":
                        decision.setdefault("scope", "FULL_PACKET")
                submit_owner_review_confirmation(args.repository, request, decisions)
            report = publish_local_reviews(
                repository=args.repository, request=request,
                node_definitions=nodes, relationship_definitions=relationships,
            )
    except (ExplorerInputError, OSError, ValueError, KeyError, TypeError) as error:
        print(f"Architecture Explorer: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
