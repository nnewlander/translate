"""Shared trust roots for Architecture Explorer review materials.

Object-specific modules validate their own Decisions and Claims.  This module
owns the one host-side rule for matching an immutable GitHub Owner/admin source
against an independently configured approval anchor.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .generator import ExplorerInputError
from .review_source import (
    _verify_owner_admin_review_source_against_anchor,
    review_source_sha256,
)


LOCAL_CONFIRMATION_SOURCE = "local-human-confirmation"
LOCAL_IMPORT_NOTE = "Imported from a local human confirmation."


@dataclass(frozen=True)
class ReviewApprovalAnchor:
    issue_id: int
    issue_number: int
    comment_id: int
    comment_created_at: str
    comment_updated_at: str
    source_receipt_sha256: str
    decision_sha256: str | None = None


@dataclass(frozen=True)
class ReviewTrustPolicy:
    """Host-owned policy; review input data can never populate this value."""

    anchors: tuple[ReviewApprovalAnchor, ...] = ()
    local_decisions: frozenset[tuple[str, str]] = frozenset()


def verify_local_decision(
    decision: dict[str, Any], source: dict[str, Any], policy: ReviewTrustPolicy,
) -> None:
    source_digest = review_source_sha256(source)
    if (
        decision["source_receipt_sha256"] != source_digest
        or (review_source_sha256(decision), source_digest) not in policy.local_decisions
    ):
        raise ExplorerInputError("Decision differs from the verified local confirmation")


def project_review_source(source: dict[str, Any]) -> dict[str, Any]:
    if source.get("kind") == LOCAL_CONFIRMATION_SOURCE:
        return {
            "status": LOCAL_CONFIRMATION_SOURCE,
            "sha256": review_source_sha256(source),
            **{key: value for key, value in source.items() if key != "kind"},
        }
    return {
        "status": "trusted-owner-admin",
        "sha256": review_source_sha256(source),
        "repository": source.get("repository", {}).get("full_name"),
        "comment_url": source.get("comment", {}).get("html_url"),
        "author": source.get("comment", {}).get("user", {}).get("login"),
        "author_association": source.get("comment", {}).get("author_association"),
        "permission": source.get("permission", {}).get("permission"),
    }


# Installed only by a separately authorized Owner change.  CLI input, review
# material, environment variables, and the selected repository cannot extend
# this host-owned tuple.
PRODUCTION_RELATIONSHIP_REVIEW_APPROVAL_ANCHORS: tuple[
    ReviewApprovalAnchor, ...
] = ()

# Host configuration records the exact installation digest authorized by the
# Owner's second confirmation. A repository passed to a CLI cannot set this.
PRODUCTION_BATCH_INSTALLATION_DIGESTS: frozenset[str] = frozenset({
    # Issue #84 second confirmation. The exact installed batch is still required.
    "1041dab86073f3ea4aea04a9b492d27e4310566b203ac360f858275780a10a08",
    # Issue #113 second confirmation for the two translate node reviews.
    "e9fdb2df7948e1fa56f6f804eafc15ab46857e3fa2ee0b4707d788e031a8a20a",
    # Issues #116, #117, and #118. Exact batches approved in one second confirmation.
    "7e6e4a2608081df8df944f12edc017215a4571c04e8eae7f37fc18e1b0f09786",
    "ab68a4711f2d1a90e9c45823ca71d46ff1698e2b90600bbf5115cd7d49411bd4",
    "5b65fe2f85ce4af9548b4325a9cda47d02a46f50c493bf8cc848272d8d664944",
    # Issue #116 T4-1 re-review, bound to comment 7378255426.
    "e4fd2e4f187698a537fa7acbc65758309616465b159dd53b214bff72db4cdab3",
})

# Per-owner host state shared by every local Worktree. Neither the selected
# repository nor its temporary directory controls this location.
HOST_REVIEW_STATE_DIRECTORY = Path.home() / ".booktrans" / "architecture-explorer"


def production_relationship_review_trust_policy() -> ReviewTrustPolicy:
    return ReviewTrustPolicy(PRODUCTION_RELATIONSHIP_REVIEW_APPROVAL_ANCHORS)


def match_trusted_review_source(
    source: dict[str, Any] | None,
    trust_policy: ReviewTrustPolicy,
    *,
    label: str,
) -> ReviewApprovalAnchor:
    if source is None:
        raise ExplorerInputError(f"{label} source is missing")
    issue = source.get("issue") if isinstance(source.get("issue"), dict) else {}
    comment = (
        source.get("comment") if isinstance(source.get("comment"), dict) else {}
    )
    for anchor in trust_policy.anchors:
        if (
            issue.get("id") == anchor.issue_id
            and issue.get("number") == anchor.issue_number
            and comment.get("id") == anchor.comment_id
            and comment.get("created_at") == anchor.comment_created_at
            and comment.get("updated_at") == anchor.comment_updated_at
        ):
            errors = _verify_owner_admin_review_source_against_anchor(
                source,
                expected_sha256=anchor.source_receipt_sha256,
            )
            if errors:
                raise ExplorerInputError(f"{label} source is untrusted: {errors}")
            return anchor
    raise ExplorerInputError(
        f"{label} source has no independently trusted approval anchor"
    )


__all__ = [
    "ReviewApprovalAnchor",
    "ReviewTrustPolicy",
    "match_trusted_review_source",
    "production_relationship_review_trust_policy",
]
