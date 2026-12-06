"""Prepare exact inputs and persist local human review decisions."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from typing import Any

from .batch_import import _material_directory_name
from .batch_review import (
    ordered_review_objects,
    prepare_batch_review,
    render_batch_checklist,
    validate_batch_decisions,
    validate_batch_review,
)
from .generator import ExplorerInputError, validate_cli_output_path
from .relationship_review import stable_review_object_key
from .review_artifacts import local_review_path, read_bound_bytes, write_review_artifact
from .source_scanner import validate_python_source_facts_digest


REQUEST_SCHEMA = "architecture-explorer.owner-review-request.v1"
CONFIRMATION_SCHEMA = "architecture-explorer.local-review-confirmation.v1"
_PROJECT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")


def _digest(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ExplorerInputError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> Any:
    raise ExplorerInputError(f"Invalid JSON constant: {value}")


def _json_object(raw: bytes) -> dict[str, Any]:
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (UnicodeError, ValueError) as error:
        raise ExplorerInputError("Invalid UTF-8 JSON review input") from error
    if not isinstance(value, dict):
        raise ExplorerInputError("Expected a JSON review object")
    return value


def _git(repository: Path, *args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=repository, text=True, encoding="utf-8", timeout=30,
        ).strip()
    except (OSError, subprocess.SubprocessError, UnicodeError) as error:
        raise ExplorerInputError("SOURCE_SNAPSHOT: failed to inspect the review checkout") from error


def _clean_checkout(repository: Path) -> dict[str, str]:
    if Path(_git(repository, "rev-parse", "--show-toplevel")).resolve() != repository:
        raise ExplorerInputError("SOURCE_SNAPSHOT: review repository must be the checkout root")
    revision = _git(repository, "rev-parse", "HEAD")
    tree = _git(repository, "rev-parse", f"{revision}^{{tree}}")
    if _git(repository, "status", "--porcelain=v1", "--untracked-files=normal"):
        raise ExplorerInputError("SOURCE_SNAPSHOT: the review checkout must be clean")
    return {"revision": revision, "tree": tree, "worktree_state": "clean"}


def _read_data(path: Path, label: str) -> tuple[dict[str, Any], dict[str, str]]:
    if path.drive.startswith("\\"):
        raise ExplorerInputError(f"{label}: expected a local Explorer input")
    try:
        resolved = path.resolve(strict=True)
        raw = resolved.read_bytes()
        document = _json_object(raw)
    except (OSError, ExplorerInputError) as error:
        raise ExplorerInputError(f"{label}: unreadable Explorer input: {path}") from error
    return document, {"path": str(resolved), "sha256": hashlib.sha256(raw).hexdigest()}


def _snapshot(document: dict[str, Any], project_id: str, source: dict[str, str], label: str) -> str:
    # Existing translate standalone output predates top-level project_id.
    project = document.get("project", {})
    if (not isinstance(project, dict) or project.get("id", project_id) != project_id
            or document.get("project_id", "translate") != project_id):
        raise ExplorerInputError(f"{label}: Explorer input belongs to another project")
    try:
        facts = document["source_facts"]
        snapshot = facts["source_snapshot"]
        worktree = snapshot["worktree"]
        if (snapshot["revision"] == source["revision"] and worktree["state"] == "clean"
                and not worktree.get("porcelain")):
            return validate_python_source_facts_digest(facts)
    except (KeyError, TypeError, AttributeError):
        pass
    raise ExplorerInputError(f"SOURCE_SNAPSHOT: {label} does not identify the exact clean checkout")


def read_v6_provenance(binding: dict[str, str], source: dict[str, str]) -> dict[str, Any]:
    page = Path(binding["path"])
    if page.name != "explorer-data.json" or page.parent.name != "standalone":
        raise ExplorerInputError("A complete V6 build is required for publication")
    path = page.parents[1] / "provenance.json"
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise ExplorerInputError("Required V6 build provenance is unavailable") from error
    if hashlib.sha256(raw).hexdigest() != binding["provenance_sha256"]:
        raise ExplorerInputError("Bound V6 build provenance changed")
    provenance = _json_object(raw)
    if (
        any(provenance.get(field) != source[field] for field in ("revision", "tree"))
        or provenance.get("standalone", {}).get(page.name) != binding["sha256"]
        or not isinstance(provenance.get("review_state"), dict)
        or not isinstance(provenance.get("derived_inputs"), dict)
    ):
        raise ExplorerInputError("V6 build provenance differs from the bound build")
    return provenance


def v6_state_bindings(
    build: dict[str, str], provenance: dict[str, Any],
) -> dict[str, dict[str, str]]:
    root = Path(build["path"]).parents[1]
    bindings = {}
    for key, selection in provenance["review_state"].items():
        batch = selection["batch"]
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", batch):
            raise ExplorerInputError("Invalid V6 historical archive name")
        kind, _, object_id = key.partition("::")
        stable_review_object_key({"kind": kind, "object_id": object_id})
        relative = f"{batch}/objects/{_material_directory_name(key)}/state.json"
        digest = provenance["derived_inputs"].get(relative)
        if not digest:
            raise ExplorerInputError(f"Required V6 derived State is missing from provenance: {key}")
        bindings[key] = {"path": str(local_review_path(root, f"state/{relative}")), "sha256": digest}
    return bindings


def read_v6_state(key: str, binding: dict[str, str]) -> bytes:
    try:
        return read_bound_bytes(binding)
    except OSError as error:
        raise ExplorerInputError(f"Required V6 derived State is unavailable: {key}") from error


def bind_release_build(
    repository: Path, path: Path,
) -> tuple[dict[str, str], dict[str, str], dict[str, Any]]:
    source = _clean_checkout(repository.resolve())
    data, binding = _read_data(path, "BUILD_INPUT")
    source["source_facts_sha256"] = _snapshot(data, "translate", source, "BUILD_INPUT")
    provenance = Path(binding["path"]).parents[1] / "provenance.json"
    binding["provenance_sha256"] = hashlib.sha256(provenance.read_bytes()).hexdigest()
    return source, binding, read_v6_provenance(binding, source)


def prepare_owner_review_request(
    *,
    repository: Path,
    project_id: str,
    review_data: Path,
    import_data: Path,
    build_data: Path,
    publish_target: Path,
    node_definitions: dict[str, Any] | None,
    relationship_definitions: dict[str, Any] | None,
    analysis: dict[str, Any],
) -> dict[str, Any]:
    """Check all targets before offering a request. A request cannot confer trust."""
    if not _PROJECT_ID.fullmatch(project_id):
        raise ExplorerInputError("Invalid review project identity")
    repository = repository.resolve()
    source = _clean_checkout(repository)
    review, review_binding = _read_data(review_data, "REVIEW_SOURCE")
    target, import_binding = _read_data(import_data, "IMPORT_TARGET")
    build, build_binding = _read_data(build_data, "BUILD_INPUT")
    source["source_facts_sha256"] = _snapshot(review, project_id, source, "REVIEW_SOURCE")
    publication = _publication_directory(repository, project_id, publish_target)
    if any(Path(binding["path"]).is_relative_to(publication) for binding in (review_binding, import_binding, build_binding)):
        raise ExplorerInputError("PUBLISH_TARGET: publication overlaps an Explorer input")

    definitions = (node_definitions, relationship_definitions, analysis)
    batch = prepare_batch_review(review, *definitions)
    for document, label in ((target, "IMPORT_TARGET"), (build, "BUILD_INPUT")):
        if _snapshot(document, project_id, source, label) != source["source_facts_sha256"]:
            raise ExplorerInputError(f"SOURCE_SNAPSHOT: {label} has different Source Facts")
        if document != review:
            try:
                target_batch = prepare_batch_review(document, *definitions)
            except ExplorerInputError as error:
                raise ExplorerInputError(f"PACKET_CHANGED: {label} could not reproduce the review Packet") from error
            if target_batch != batch:
                raise ExplorerInputError(f"PACKET_CHANGED: {label} produced a different review Packet")
    page = Path(build_binding["path"])
    if project_id == "translate" and (page.parent.name, page.name) == ("standalone", "explorer-data.json"):
        provenance = page.parents[1] / "provenance.json"
        try:
            build_binding["provenance_sha256"] = hashlib.sha256(provenance.read_bytes()).hexdigest()
        except OSError as error:
            raise ExplorerInputError("Required V6 build provenance is unavailable") from error
        provenance_data = read_v6_provenance(build_binding, source)
        for key, binding in v6_state_bindings(build_binding, provenance_data).items():
            read_v6_state(key, binding)
    if _clean_checkout(repository) != {k: source[k] for k in ("revision", "tree", "worktree_state")}:
        raise ExplorerInputError("SOURCE_SNAPSHOT: the checkout changed during review preflight")
    request = {
        "schema": REQUEST_SCHEMA,
        "project_id": project_id,
        "source": source,
        "review_data": review_binding,
        "import_data": import_binding,
        "build_data": build_binding,
        "publish_target": str(publication),
        "batch": batch,
    }
    request["request_sha256"] = _digest(request)
    return request


def _check_request(request: dict[str, Any]) -> None:
    fields = {"schema", "project_id", "source", "review_data", "import_data", "build_data",
              "publish_target", "batch", "request_sha256"}
    if (set(request) != fields or request["schema"] != REQUEST_SCHEMA
            or not isinstance(request["project_id"], str) or not _PROJECT_ID.fullmatch(request["project_id"])
            or not isinstance(request["publish_target"], str)):
        raise ExplorerInputError("Invalid local review request")
    if _digest({key: value for key, value in request.items() if key != "request_sha256"}) != request["request_sha256"]:
        raise ExplorerInputError("Local review request content changed")
    validate_batch_review(request["batch"])


def _project_repository(repository: Path) -> Path:
    common = Path(_git(repository, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    if common.name != ".git":
        raise ExplorerInputError("Expected a non-bare shared project repository")
    return common.parent.resolve()


def _review_material_digest(request: dict[str, Any]) -> str:
    """Identify the bound material independently of its review presentation."""
    return _digest({
        "project_id": request["project_id"],
        "source": request["source"],
        "review_data": request["review_data"],
        "import_data": request["import_data"],
        "build_data": request["build_data"],
        "publish_target": request["publish_target"],
        "packets": {
            key: item["packet"]["packet_sha256"] for key, item in request["batch"]["objects"].items()
        },
    })


def owner_review_release_directory(repository: Path, project_id: str) -> Path:
    if not _PROJECT_ID.fullmatch(project_id):
        raise ExplorerInputError("Invalid review project identity")
    project_repository = _project_repository(repository)
    relative = Path("output/architecture-explorer/local-release") / project_id
    expected = project_repository / relative
    actual = validate_cli_output_path(project_repository, relative, directory=True)
    if actual != expected or not actual.is_dir():
        raise ExplorerInputError(f"PUBLISH_TARGET: expected an existing project release directory at {expected}")
    return actual


def _publication_directory(repository: Path, project_id: str, target: Path) -> Path:
    expected = owner_review_release_directory(repository, project_id)
    if target != expected:
        raise ExplorerInputError(f"PUBLISH_TARGET: expected the project release directory at {expected}")
    return expected


def owner_review_confirmation_path(repository: Path, request: dict[str, Any]) -> Path:
    """Locate the one confirmation slot shared by every worktree of this project."""
    _check_request(request)
    material_id = _review_material_digest(request)
    return _confirmation_path(repository, request["project_id"], f"local-confirmation-{material_id}.json")


def _confirmation_path(repository: Path, project_id: str, name: str) -> Path:
    root = _project_repository(repository)
    relative = Path("output/architecture-explorer/local-confirmations") / project_id / name
    path = validate_cli_output_path(root, relative, directory=False)
    if path != root / relative:
        raise ExplorerInputError("Local confirmation slot must not be redirected")
    return path


def check_owner_review_request(repository: Path, request: dict[str, Any]) -> dict[str, Any] | None:
    """Check the prepared request and its current inputs before display or submission."""
    _check_request(request)
    repository = repository.resolve()
    source = _clean_checkout(repository)
    approved_source = request["source"]
    if source != {key: approved_source[key] for key in source}:
        raise ExplorerInputError("SOURCE_SNAPSHOT: checkout no longer matches the review request")
    target = _publication_directory(repository, request["project_id"], Path(request["publish_target"]))
    for field in ("review_data", "import_data", "build_data"):
        binding = request[field]
        document, current = _read_data(Path(binding["path"]), field.upper())
        if (current != {key: binding[key] for key in ("path", "sha256")} or Path(current["path"]).is_relative_to(target)
                or _snapshot(document, request["project_id"], source, field.upper())
                != approved_source["source_facts_sha256"]):
            raise ExplorerInputError(f"{field.upper()}: input changed or overlaps publication")
    build = request["build_data"]
    return read_v6_provenance(build, approved_source) if "provenance_sha256" in build else None


def _validate_local_decisions(request: dict[str, Any], decisions: dict[str, Any]) -> None:
    validate_batch_decisions(request["batch"], decisions, local=True)


def read_owner_review_confirmation(path: Path, expected_request: dict[str, Any]) -> dict[str, Any]:
    """Read a submitted decision against the consumer's independently prepared request.

    The digest detects inconsistent data. This is a local human-confirmation record,
    made under the same-account operating model, and provides no identity proof.
    """
    record = _read_confirmation(
        path, "import-and-publish", {"request", "decisions"},
        "No local confirmation has been submitted for this batch",
    )
    _check_request(expected_request)
    _check_request(record["request"])
    if _review_material_digest(record["request"]) != _review_material_digest(expected_request):
        raise ExplorerInputError("Local confirmation differs from the expected project, material or publication target")
    _validate_local_decisions(expected_request, record["decisions"])
    return record


def _read_confirmation(path: Path, purpose: str, fields: set[str], missing: str) -> dict[str, Any]:
    try:
        record = _json_object(path.read_bytes())
    except FileNotFoundError as error:
        raise ExplorerInputError(missing) from error
    except OSError as error:
        raise ExplorerInputError("Cannot read the local confirmation record") from error
    envelope = {"schema", "source", "purpose", "submitted_at", "confirmation_id"}
    if (path.name.lower().endswith(".pending") or set(record) != envelope | fields
            or record["schema"] != CONFIRMATION_SCHEMA
            or record["source"] != "local-human-confirmation" or record["purpose"] != purpose):
        raise ExplorerInputError("Expected a submitted local confirmation record")
    unsigned = {key: value for key, value in record.items() if key != "confirmation_id"}
    if _digest(unsigned) != record["confirmation_id"]:
        raise ExplorerInputError("Local confirmation record content changed")
    return record


def _new_confirmation(purpose: str, **material: Any) -> dict[str, Any]:
    record = {
        "schema": CONFIRMATION_SCHEMA,
        "source": "local-human-confirmation",
        "purpose": purpose,
        "submitted_at": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
        **material,
    }
    record["confirmation_id"] = _digest(record)
    return record


def owner_release_confirmation(
    repository: Path, version: str, target: Path, *, submit: bool = False,
) -> dict[str, Any]:
    """Record or read the Owner's local authorization for this exact release."""
    binding = {"version": version, "publish_target": str(target)}
    name = f"release-confirmation-{_digest(binding)}.json"
    if target == owner_review_release_directory(repository, "translate"):
        path = _confirmation_path(repository, "translate", name)
    else:
        path = local_review_path(target, name)
    if submit and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        write_review_artifact(path, _new_confirmation("publish-prepared-release", **binding))
    record = _read_confirmation(
        path, "publish-prepared-release", set(binding),
        "No Owner publication authorization has been submitted for this candidate and target",
    )
    if any(record[field] != value for field, value in binding.items()):
        raise ExplorerInputError("Owner publication authorization differs from the candidate or target")
    return record


def submit_owner_review_confirmation(
    repository: Path,
    request: dict[str, Any],
    decisions: dict[str, Any],
) -> dict[str, Any]:
    """Commit only the Owner's explicit decisions once."""
    path = owner_review_confirmation_path(repository, request)
    _validate_local_decisions(request, decisions)

    def existing() -> dict[str, Any]:
        confirmation = read_owner_review_confirmation(path, request)
        if _digest(confirmation["decisions"]) != _digest(decisions):
            raise ExplorerInputError("This batch already has different submitted decisions")
        return confirmation

    if path.exists():
        return existing()
    check_owner_review_request(repository, request)
    record = _new_confirmation("import-and-publish", request=request, decisions=decisions)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_review_artifact(path, record)
    except ExplorerInputError:
        if path.exists():
            return existing()
        raise
    return read_owner_review_confirmation(path, request)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline Architecture Explorer local human confirmation")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--project-id", required=True)
    for name in ("repository", "review-data", "import-data", "build-data", "publish-target", "analysis", "output"):
        prepare.add_argument(f"--{name}", type=Path, required=True)
    prepare.add_argument("--node-definitions", type=Path)
    prepare.add_argument("--relationship-definitions", type=Path)
    preview = commands.add_parser("preview")
    preview.add_argument("--details", action="store_true")
    submit = commands.add_parser("submit")
    submit.add_argument("--request-sha256", required=True)
    submit.add_argument("--decisions", type=Path, required=True)
    submit.add_argument("--publish", action="store_true", required=True)
    for command in (preview, submit):
        command.add_argument("--repository", type=Path, required=True)
        command.add_argument("--request", type=Path, required=True)
    read = commands.add_parser("read")
    read.add_argument("--request", type=Path, required=True)
    read.add_argument("--confirmation", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "read":
        record = read_owner_review_confirmation(args.confirmation, _json_object(args.request.read_bytes()))
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return 0
    if args.command in {"preview", "submit"}:
        request_path = args.request.resolve(strict=True)
        request = _json_object(request_path.read_bytes())
        _check_request(request)
        repository = args.repository.resolve()
        try:
            relative = request_path.relative_to(repository)
        except ValueError as error:
            raise ExplorerInputError("Review request must be in the repository output directory") from error
        validate_cli_output_path(repository, relative, directory=False)
        target = owner_review_confirmation_path(repository, request)
        if request_path == target:
            raise ExplorerInputError("Review request overlaps the project confirmation slot")
        if args.command == "preview":
            provenance = check_owner_review_request(repository, request)
            if provenance is not None:
                for key, binding in v6_state_bindings(request["build_data"], provenance).items():
                    read_v6_state(key, binding)
            if target.exists():
                read_owner_review_confirmation(target, request)
            batch = request["batch"]
            view = {
                "request_sha256": request["request_sha256"],
                "project_id": request["project_id"],
                "publish_target": request["publish_target"],
                "source": request["source"],
                "already_submitted": target.exists(),
                "objects": [
                    {"number": number, "key": key, "name": item["analysis"]["display_name"]}
                    for number, (key, item) in enumerate(ordered_review_objects(batch), 1)
                ],
                "materials": render_batch_checklist(batch, local_submission=True, include_details=args.details),
            }
            print(json.dumps(view, ensure_ascii=False))
            return 0
        if args.request_sha256 != request["request_sha256"]:
            raise ExplorerInputError("Request no longer matches the displayed review batch")
        decisions = _json_object(args.decisions.read_bytes())
        for decision in decisions.values():
            if isinstance(decision, dict) and decision.get("result") == "APPROVED":
                decision.setdefault("scope", "FULL_PACKET")
        record = submit_owner_review_confirmation(repository, request, decisions)
        print(json.dumps({
            "confirmation": str(target),
            "confirmation_id": record["confirmation_id"],
            "pending_objects": sorted(request["batch"]["objects"].keys() - decisions.keys()),
        }, ensure_ascii=False))
        return 0
    request = prepare_owner_review_request(
        repository=args.repository,
        project_id=args.project_id,
        review_data=args.review_data,
        import_data=args.import_data,
        build_data=args.build_data,
        publish_target=args.publish_target,
        node_definitions=_json_object(args.node_definitions.read_bytes()) if args.node_definitions else None,
        relationship_definitions=(
            _json_object(args.relationship_definitions.read_bytes()) if args.relationship_definitions else None
        ),
        analysis=_json_object(args.analysis.read_bytes()),
    )
    inputs = tuple(path for path in (
        args.review_data, args.import_data, args.build_data, args.node_definitions,
        args.relationship_definitions, args.analysis,
    ) if path is not None)
    output = validate_cli_output_path(args.repository, args.output, directory=False, inputs=inputs)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_review_artifact(output, request)
    print(f"review_request={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
