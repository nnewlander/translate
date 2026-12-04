"""Materialize Decisions from a verified local confirmation using batch import."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .batch_import import (
    FaultInjector,
    _import_review_batch,
    _read_batch_files,
    _read_manifest,
)
from .generator import ExplorerInputError
from .node_review_definitions import NODE_REVIEW_DECISION_V2_SCHEMA
from .node_review_v2_continuity import evaluate_node_review_v2_state
from .owner_review import read_owner_review_confirmation
from .relationship_review import (
    RELATIONSHIP_REVIEW_DECISION_SCHEMA,
    evaluate_relationship_review_state,
)
from .review_source import review_source_sha256
from .review_trust import LOCAL_CONFIRMATION_SOURCE, LOCAL_IMPORT_NOTE, ReviewTrustPolicy


def _materials(record: dict[str, Any]) -> dict[str, dict[str, Any]]:
    request = record["request"]
    result = {}
    for key, selected in record["decisions"].items():
        if selected["result"] == "DEFERRED":
            continue
        packet = request["batch"]["objects"][key]["packet"]
        node = key.startswith("candidate-node::")
        source = {
            "kind": LOCAL_CONFIRMATION_SOURCE,
            "project_id": request["project_id"],
            "confirmation_id": record["confirmation_id"],
            "submitted_at": record["submitted_at"],
            "packet_sha256": packet["packet_sha256"],
            **{field: selected[field] for field in ("reason", "scope") if field in selected},
        }
        decision_digest = review_source_sha256({"confirmation_id": record["confirmation_id"], "object": key})
        decision = {
            "schema": NODE_REVIEW_DECISION_V2_SCHEMA if node else RELATIONSHIP_REVIEW_DECISION_SCHEMA,
            "decision_id": f"local-confirmation:{decision_digest}",
            "result": selected["result"],
            "review_notes": LOCAL_IMPORT_NOTE,
            "source_receipt_sha256": review_source_sha256(source),
            **{field: packet[field] for field in ("object_key", "reviewed_source_snapshot", "inputs", "claims")},
        }
        if node and "rejection_basis" in selected:
            decision["rejection_basis"] = selected["rejection_basis"]
        result[key] = {"decision": decision, "source": source}
    return result


def _review_bindings(
    record: dict[str, Any], materials: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], ReviewTrustPolicy]:
    batch = record["request"]["batch"]
    confirmation_id = record["confirmation_id"]
    bindings = {
        "batch_id": confirmation_id,
        "batch_sha256": batch["batch_sha256"],
        "confirmation_sha256": confirmation_id,
        "confirmation_id": confirmation_id,
        "objects": {
            key: {
                "object_key": item["decision"]["object_key"],
                "decision_id": item["decision"]["decision_id"],
                "decision_sha256": review_source_sha256(item["decision"]),
                "source_receipt_sha256": review_source_sha256(item["source"]),
            }
            for key, item in materials.items()
        },
    }
    policy = ReviewTrustPolicy(local_decisions=frozenset(
        (binding["decision_sha256"], binding["source_receipt_sha256"])
        for binding in bindings["objects"].values()
    ))
    return bindings, policy


def read_local_reviews(
    directory: Path, record: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], ReviewTrustPolicy]:
    if read_owner_review_confirmation(directory / "confirmation.json", record["request"]) != record:
        raise ExplorerInputError("Archived confirmation differs from the original")
    bindings, policy = _review_bindings(record, _materials(record))
    stored = _read_batch_files(directory, _read_manifest(directory), bindings, policy, initial_state=True)
    loaded = {}
    for key, item in stored.items():
        evaluate = (
            evaluate_node_review_v2_state if key.startswith("candidate-node::")
            else evaluate_relationship_review_state
        )
        loaded[key] = {
            "decision": item.decision,
            "source": item.source,
            "state": evaluate(item.decision, item.directory / "state.json"),
        }
    return loaded, policy


def import_local_reviews(
    *,
    path: Path,
    expected_request: dict[str, Any],
    explorer: dict[str, Any],
    node_definitions: dict[str, Any] | None,
    relationship_definitions: dict[str, Any] | None,
    directory: Path,
    fault_injector: FaultInjector | None = None,
) -> tuple[dict[str, Any], dict[str, dict[str, Any]], ReviewTrustPolicy]:
    record = read_owner_review_confirmation(path, expected_request)
    materials = _materials(record)
    bindings, policy = _review_bindings(record, materials)
    result = _import_review_batch(
        explorer, record["request"]["batch"], record, node_definitions, relationship_definitions,
        materials, bindings, directory, assessed_at=record["submitted_at"],
        trust_policy=policy, fault_injector=fault_injector,
    )
    if result["errors"]:
        raise ExplorerInputError(f"{result['status']}: {result['errors']}")
    loaded, verified_policy = read_local_reviews(directory, record)
    return result, loaded, verified_policy
