from __future__ import annotations

from copy import deepcopy
import importlib
import inspect
import json
from pathlib import Path
import shutil

import pytest

import booktrans.architecture_explorer as explorer_api
import booktrans.architecture_explorer.node_review_definitions as definition_api
from booktrans.architecture_explorer.generator import ExplorerInputError
from booktrans.architecture_explorer.node_review import (
    _NodeReviewApprovalAnchor as NodeReviewApprovalAnchor,
    _NodeReviewTrustPolicy as NodeReviewTrustPolicy,
    _verify_node_review_materials,
    import_node_review_from_github,
    verify_node_review_materials,
)
from booktrans.architecture_explorer.node_review_definitions import (
    build_node_review_packets,
    render_node_review_decision_body,
    validate_node_review_definitions,
)
from booktrans.architecture_explorer.node_review_v2_continuity import (
    update_node_review_v2_state,
)
from booktrans.architecture_explorer.review_cli import (
    _main as _review_main_with_test_policy,
    _parser,
    main as review_main,
)
from booktrans.architecture_explorer.review_source import review_source_sha256
from test_t8_node_review import (
    _canonical_sha256,
    _fixture_materials,
    _fixture_policy,
    _fixture_source,
    _projected_node_review,
    _published_explorer,
    _source_evidence_record,
    _target,
    REPOSITORY,
)
from t5_lite_fixture import commit, create_source_repository, historical_candidate_bytes


review_cli_module = importlib.import_module("booktrans.architecture_explorer.review_cli")


def test_supported_python_api_has_no_projection_or_trust_root_injection() -> None:
    assert not hasattr(explorer_api, "apply_node_review")
    assert not hasattr(explorer_api, "project_node_reviews")
    assert "project_node_reviews" not in explorer_api.__all__
    assert "project_node_reviews" not in definition_api.__all__
    assert "trust_policy" not in inspect.signature(
        import_node_review_from_github
    ).parameters
    assert "trust_policy" not in inspect.signature(
        verify_node_review_materials
    ).parameters
    assert "node_review_trust_policy" not in inspect.signature(review_main).parameters


def test_locally_self_signed_owner_admin_receipt_cannot_grant_current() -> None:
    explorer = _published_explorer()
    source, decision = _fixture_materials(explorer)

    with pytest.raises(ExplorerInputError, match="independently trusted"):
        verify_node_review_materials(
            explorer,
            decision,
            source,
        )


def test_public_cli_exposes_node_review_import_before_offline_build() -> None:
    commands = _parser()._subparsers._group_actions[0].choices

    assert "import-node-review" in commands


@pytest.mark.parametrize(
    ("node_review_args", "expected_error"),
    (
        (
            ("--legacy-node-review-v1", "--node-review-decision", "decision.json"),
            "supplied together",
        ),
        (
            ("--legacy-node-review-v1", "--node-review-source", "source.json"),
            "supplied together",
        ),
        (
            (
                "--node-review-decision", "decision.json",
                "--node-review-source", "source.json",
            ),
            "explicit --legacy-node-review-v1",
        ),
        (
            (
                "--legacy-node-review-v1",
                "--node-review-definitions", "definitions.json",
            ),
            "mutually exclusive",
        ),
        (
            ("--node-review-material-directory", "materials"),
            "require Review Definitions",
        ),
        (
            ("--legacy-node-review-v1", "--node-review-state", "state.json"),
            "State requires a Decision and source receipt",
        ),
    ),
)
def test_invalid_node_review_build_shape_fails_before_source_scan(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    node_review_args: tuple[str, ...],
    expected_error: str,
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    output = repository / "output/site"
    candidate = tmp_path / "candidate.json"
    review_mapping = tmp_path / "review-mapping.json"
    candidate.write_text("{}", encoding="utf-8")
    review_mapping.write_text("{}", encoding="utf-8")
    base_args = [
        "build",
        "--repository", str(repository),
        "--snapshot", str(tmp_path / "snapshot.json"),
        "--mapping", str(tmp_path / "mapping.json"),
        "--candidate", str(candidate),
        "--review-mapping", str(review_mapping),
        "--web-assets", str(tmp_path / "web"),
        "--output-directory", "output/site",
        *node_review_args,
    ]
    scan_calls = 0

    def unexpected_scan(_repository: Path) -> dict[str, object]:
        nonlocal scan_calls
        scan_calls += 1
        raise AssertionError("source scan must not run for an invalid build shape")

    monkeypatch.setattr(
        review_cli_module,
        "publish_reviewed_explorer",
        lambda *_args, **_kwargs: {},
    )
    monkeypatch.setattr(
        review_cli_module,
        "scan_python_source_facts",
        unexpected_scan,
    )

    with pytest.raises(ExplorerInputError, match=expected_error):
        _review_main_with_test_policy(
            base_args,
            node_review_trust_policy=_fixture_policy(),
        )

    assert scan_calls == 0
    assert not output.exists()


def test_relationship_and_claims_cannot_self_prove_formal_dependency() -> None:
    explorer = _published_explorer()
    source, decision = _fixture_materials(explorer)
    relationship = explorer["architecture"]["relationships"][0]
    forged_evidence_ids = list(reversed(relationship["evidence_ids"]))
    relationship["review_decision"] = deepcopy(relationship["review_decision"])
    relationship["review_decision"]["decision_id"] = "github-comment:forged"
    relationship["review_decision"]["reviewed_source_snapshot"]["revision"] = "f" * 40
    relationship["evidence_ids"] = forged_evidence_ids

    with pytest.raises(ExplorerInputError, match="authoritative T3"):
        _verify_node_review_materials(
            explorer,
            decision,
            source,
            trust_policy=_fixture_policy(),
        )


@pytest.mark.parametrize(
    ("decision_result", "expected_projection"),
    (("APPROVED", "Current · Approved"), ("REJECTED", "Current · Rejected")),
    ids=("approved", "rejected"),
)
def test_github_import_flows_through_offline_build_to_generated_site(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    decision_result: str,
    expected_projection: str,
) -> None:
    scan_calls = 0
    real_scan = review_cli_module.scan_python_source_facts

    def counted_scan(repository: Path) -> dict[str, object]:
        nonlocal scan_calls
        scan_calls += 1
        return real_scan(repository)

    monkeypatch.setattr(
        review_cli_module,
        "scan_python_source_facts",
        counted_scan,
    )
    repository = create_source_repository(tmp_path)
    for relative in (
        "scripts/production/production_campaign_supervisor.ps1",
        "scripts/production/run_qwen_deterministic_worker.py",
        "src/booktrans/ooxml/extractor.py",
        "src/booktrans/ooxml/translation_view.py",
        "scripts/write_full_book_translation_scope.py",
        "src/booktrans/production_worker/selection.py",
        "src/booktrans/production_worker/pipeline.py",
        "src/booktrans/production_worker/qa.py",
        "src/booktrans/production_worker/semantic_review_run.py",
        "src/booktrans/providers/qwen_max.py",
        "src/booktrans/providers/qwen_mt.py",
        "src/booktrans/providers/repair_gate.py",
        "src/booktrans/providers/router.py",
        "src/booktrans/production_worker/production_checkpoint.py",
        "src/booktrans/harness/tagged_roundtrip.py",
        "src/booktrans/harness/package_preservation.py",
        "src/booktrans/ooxml/tagged_projection.py",
        "scripts/advance_full_book_batch013.py",
    ):
        destination = repository / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPOSITORY / relative, destination)
    commit(repository, "add T8 source facts")

    explorer = _published_explorer()
    source, _ = _fixture_materials(explorer, result=decision_result)
    policy = _fixture_policy()
    comment_id = source["comment"]["id"]
    explorer_input = tmp_path / "explorer-data.json"
    explorer_input.write_text(json.dumps(explorer, ensure_ascii=False), encoding="utf-8")
    decision_path = repository / "output/node-review-decision.json"
    source_path = repository / "output/node-review-source.json"
    decision_output = Path("output/node-review-decision.json")
    source_output = Path("output/node-review-source.json")

    responses = {
        "repos/nnewlander/translate": source["repository"],
        "repos/nnewlander/translate/issues/999999": source["issue"],
        f"repos/nnewlander/translate/issues/comments/{comment_id}": source["comment"],
        "repos/nnewlander/translate/collaborators/nnewlander/permission": source["permission"],
    }

    def github_api(endpoint: str) -> dict:
        return deepcopy(responses[endpoint])

    import_args = [
        "import-node-review",
        "--repository", str(repository),
        "--explorer-data", str(explorer_input),
        "--issue", "999999",
        "--comment-id", str(comment_id),
        "--decision-output", str(decision_output),
        "--source-output", str(source_output),
    ]
    with pytest.raises(ExplorerInputError, match="independently trusted"):
        review_main(import_args, github_api=github_api)

    if decision_result == "APPROVED":
        evidence_id = _target(explorer)["source_assignment"]["evidence_ids"][0]
        for mutation in (
            "snippet",
            "normalized-snippet-hash",
            "structural-anchor",
            "role",
            "duplicate-id",
        ):
            tampered = deepcopy(explorer)
            evidence = _source_evidence_record(tampered, evidence_id)
            if mutation == "snippet":
                evidence["snippet"] += "\n# changed launch behavior"
            elif mutation == "normalized-snippet-hash":
                evidence["normalized_snippet_sha256"] = "0" * 64
            elif mutation == "structural-anchor":
                evidence["structural_anchor"] = "powershell:function:NearbyLaunch"
            elif mutation == "role":
                evidence["evidence_kind"] = "powershell_script_binding"
            else:
                tampered["source_facts"]["modules"][0]["entries"].append(
                    {"kind": "duplicate-fixture", "evidence": deepcopy(evidence)}
                )
            explorer_input.write_text(
                json.dumps(tampered, ensure_ascii=False),
                encoding="utf-8",
            )
            with pytest.raises(
                ExplorerInputError,
                match="Evidence|duplicate|ambiguous",
            ):
                _review_main_with_test_policy(
                    import_args,
                    github_api=github_api,
                    node_review_trust_policy=policy,
                )
            assert not decision_path.exists()
            assert not source_path.exists()

        relocatable = deepcopy(explorer)
        evidence = _source_evidence_record(relocatable, evidence_id)
        evidence["current_location"] = {"line_start": 1224, "line_end": 1291}
        evidence["file_sha256"] = "f" * 64
        unrelated = next(
            item
            for module in relocatable["source_facts"]["modules"]
            for collection in (module.get("entries", []), module.get("direct_imports", []))
            for item in collection
            if isinstance(item.get("evidence"), dict)
            and item["evidence"].get("evidence_id")
            not in _target(relocatable)["source_assignment"]["evidence_ids"]
        )["evidence"]
        unrelated["snippet"] = "unrelated source fact changed"
        unrelated["file_sha256"] = "e" * 64
        explorer_input.write_text(
            json.dumps(relocatable, ensure_ascii=False),
            encoding="utf-8",
        )

    assert _review_main_with_test_policy(
        import_args,
        github_api=github_api,
        node_review_trust_policy=policy,
    ) == 0

    review_state = repository / "output/review-state.json"
    review_state_args = [
        "update-review-state",
        "--repository", str(repository),
        "--candidate", str(REPOSITORY / "architecture-explorer/review-inputs/supervisor-worker-857a4b8.json"),
        "--review-mapping", str(REPOSITORY / "architecture-explorer/reviews/supervisor-worker.v1.json"),
        "--review-source", str(REPOSITORY / "architecture-explorer/reviews/supervisor-worker.source.v1.json"),
        "--review-state", "output/review-state.json",
        "--assessed-at", "2026-11-12T00:00:00Z",
    ]
    assert review_main(review_state_args) == 0

    node_review_state = repository / "output/node-review-state.json"
    node_review_state_args = [
        "update-node-review-state",
        "--repository", str(repository),
        "--explorer-data", str(explorer_input),
        "--node-review-decision", str(decision_path),
        "--node-review-source", str(source_path),
        "--node-review-state", "output/node-review-state.json",
        "--assessed-at", "2026-11-12T00:01:00Z",
    ]
    assert _review_main_with_test_policy(
        node_review_state_args,
        node_review_trust_policy=policy,
    ) == 0

    site = repository / "output/site"
    fragments = [
        REPOSITORY / f"architecture-explorer/candidates/{name}.v1.json"
        for name in (
            "document-understanding",
            "scope-and-request",
            "translation-execution",
            "quality-and-repair",
            "production-evidence",
            "production-control",
            "candidate-and-release",
        )
    ]
    build_args = [
        "build",
        "--repository", str(repository),
        "--snapshot", str(REPOSITORY / "output/architecture-explorer/t1-delivery-4be1c19/snapshot.json"),
        "--mapping", str(REPOSITORY / "architecture-explorer/modules.json"),
        "--candidate", str(REPOSITORY / "architecture-explorer/review-inputs/supervisor-worker-857a4b8.json"),
        "--review-mapping", str(REPOSITORY / "architecture-explorer/reviews/supervisor-worker.v1.json"),
        "--review-source", str(REPOSITORY / "architecture-explorer/reviews/supervisor-worker.source.v1.json"),
        "--review-state", str(review_state),
        "--navigation", str(REPOSITORY / "architecture-explorer/navigation.v1.json"),
    ]
    historical_inputs = tmp_path / "t6-candidates"
    historical_inputs.mkdir()
    for fragment in fragments:
        if fragment.name == "production-control.v1.json":
            historical = fragment  # Preserve the legacy binding to checkout bytes.
        else:
            historical = historical_inputs / fragment.name
            historical.write_bytes(historical_candidate_bytes(fragment))
        build_args.extend(("--candidate-fragment", str(historical)))
    build_args.extend(
        (
            "--legacy-node-review-v1",
            "--node-review-decision", str(decision_path),
            "--node-review-source", str(source_path),
            "--node-review-state", str(node_review_state),
            "--web-assets", str(REPOSITORY / "architecture-explorer/web"),
            "--output-directory", "output/site",
        )
    )
    implicit_legacy_args = list(build_args)
    implicit_legacy_args.remove("--legacy-node-review-v1")
    with pytest.raises(ExplorerInputError, match="explicit --legacy-node-review-v1"):
        _review_main_with_test_policy(
            implicit_legacy_args,
            node_review_trust_policy=policy,
        )
    if decision_result == "APPROVED":
        decision_only_args = list(build_args)
        source_option = decision_only_args.index("--node-review-source")
        del decision_only_args[source_option : source_option + 2]
        with pytest.raises(ExplorerInputError, match="supplied together"):
            review_main(decision_only_args)

        source_only_args = list(build_args)
        decision_option = source_only_args.index("--node-review-decision")
        del source_only_args[decision_option : decision_option + 2]
        with pytest.raises(ExplorerInputError, match="supplied together"):
            review_main(source_only_args)

        missing_state_args = list(build_args)
        state_option = missing_state_args.index("--node-review-state")
        del missing_state_args[state_option : state_option + 2]
        output_option = missing_state_args.index("--output-directory")
        missing_state_args[output_option + 1] = "output/site-missing-node-state"
        assert _review_main_with_test_policy(
            missing_state_args,
            node_review_trust_policy=policy,
        ) == 0
        missing_state_site = repository / "output/site-missing-node-state"
        missing_state_data = json.loads(
            (missing_state_site / "explorer-data.json").read_text(encoding="utf-8")
        )
        assert _projected_node_review(missing_state_data)["projection"] == "Unknown"

    with pytest.raises(ExplorerInputError, match="independently trusted"):
        review_main(build_args)

    assert _review_main_with_test_policy(
        build_args,
        node_review_trust_policy=policy,
    ) == 0

    generated = json.loads((site / "explorer-data.json").read_text(encoding="utf-8"))
    projected_review = _projected_node_review(generated)
    assert projected_review["projection"] == expected_projection
    persisted_node_state = json.loads(node_review_state.read_text(encoding="utf-8"))
    assert projected_review["state"]["evaluated_source_snapshot"] == (
        persisted_node_state["evaluated_source_snapshot"]
    )
    assert projected_review["state"]["current_evidence_locations"] == (
        persisted_node_state["current_evidence_locations"]
    )
    generated_javascript = (site / "explorer-data.js").read_text(encoding="utf-8")
    assert expected_projection in generated_javascript
    assert persisted_node_state["current_evidence_locations"][0]["path"] in (
        generated_javascript
    )

    generic_v1_args = list(build_args)
    generic_v1_args.remove("--legacy-node-review-v1")
    generic_v1_args.extend(
        (
            "--node-review-definitions",
            str(REPOSITORY / "architecture-explorer/review-definitions/node-reviews.v1.json"),
        )
    )
    generic_output_option = generic_v1_args.index("--output-directory")
    generic_v1_args[generic_output_option + 1] = "output/generic-v1-site"
    assert _review_main_with_test_policy(
        generic_v1_args,
        node_review_trust_policy=policy,
    ) == 0
    generic_v1_data = json.loads(
        (repository / "output/generic-v1-site/explorer-data.json").read_text(
            encoding="utf-8"
        )
    )
    generic_v1_review = _projected_node_review(generic_v1_data)
    assert generic_v1_review["projection"] == expected_projection
    assert generic_v1_review["state"]["evaluated_source_snapshot"] == (
        persisted_node_state["evaluated_source_snapshot"]
    )
    assert generic_v1_review["state"]["current_evidence_locations"] == (
        persisted_node_state["current_evidence_locations"]
    )

    if decision_result == "APPROVED":
        definitions = validate_node_review_definitions(
            json.loads(
                (
                    REPOSITORY
                    / "architecture-explorer/review-definitions/node-reviews.v1.json"
                ).read_text(encoding="utf-8")
            )
        )
        worker_definition = next(
            item
            for item in definitions
            if item["object_key"]["node_id"] == "worker-launch-boundary"
        )
        packet = build_node_review_packets(explorer, [worker_definition])[
            "candidate-node::worker-launch-boundary"
        ]
        v2_source = deepcopy(source)
        v2_decision = {
            "schema": "architecture-explorer.node-review-decision.v2",
            "decision_id": f"github-comment:{v2_source['comment']['id']}",
            "object_key": packet["object_key"],
            "result": "APPROVED",
            "reviewed_source_snapshot": packet["reviewed_source_snapshot"],
            "review_notes": "Imported from a pinned GitHub Owner/admin review source.",
            "source_receipt_sha256": "pending",
            "inputs": packet["inputs"],
            "claims": packet["claims"],
        }
        v2_source["comment"]["body"] = render_node_review_decision_body(v2_decision)
        v2_decision["source_receipt_sha256"] = review_source_sha256(v2_source)
        v2_source["comment"]["body"] = render_node_review_decision_body(v2_decision)
        v2_policy = NodeReviewTrustPolicy(
            (
                NodeReviewApprovalAnchor(
                    issue_id=v2_source["issue"]["id"],
                    issue_number=v2_source["issue"]["number"],
                    comment_id=v2_source["comment"]["id"],
                    comment_created_at=v2_source["comment"]["created_at"],
                    comment_updated_at=v2_source["comment"]["updated_at"],
                    source_receipt_sha256=v2_decision["source_receipt_sha256"],
                ),
            )
        )
        v2_materials = repository / "output/v2-worker-materials"
        v2_materials.mkdir(parents=True)
        (v2_materials / "decision.json").write_text(
            json.dumps(v2_decision, ensure_ascii=False), encoding="utf-8"
        )
        (v2_materials / "source.json").write_text(
            json.dumps(v2_source, ensure_ascii=False), encoding="utf-8"
        )
        update_node_review_v2_state(
            generic_v1_data,
            worker_definition,
            v2_decision,
            v2_source,
            v2_materials / "state.json",
            assessed_at="2026-11-20T12:30:00Z",
            trust_policy=v2_policy,
        )
        v2_args = list(build_args)
        for option in (
            "--node-review-decision",
            "--node-review-source",
            "--node-review-state",
        ):
            option_index = v2_args.index(option)
            del v2_args[option_index : option_index + 2]
        v2_args.remove("--legacy-node-review-v1")
        v2_args.extend(
            (
                "--node-review-definitions",
                str(
                    REPOSITORY
                    / "architecture-explorer/review-definitions/node-reviews.v1.json"
                ),
                "--node-review-material-directory",
                str(v2_materials),
            )
        )
        v2_output_option = v2_args.index("--output-directory")
        v2_args[v2_output_option + 1] = "output/generic-v2-site"
        assert _review_main_with_test_policy(
            v2_args,
            node_review_trust_policy=v2_policy,
        ) == 0
        v2_site = repository / "output/generic-v2-site"
        v2_data = json.loads(
            (v2_site / "explorer-data.json").read_text(encoding="utf-8")
        )
        v2_review = _projected_node_review(v2_data)
        persisted_v2_state = json.loads(
            (v2_materials / "state.json").read_text(encoding="utf-8")
        )
        assert v2_review["projection"] == "Current · Approved"
        assert v2_review["state"]["evaluated_source_snapshot"] == (
            persisted_v2_state["evaluated_source_snapshot"]
        )
        assert v2_review["state"]["current_evidence_locations"] == (
            persisted_v2_state["current_evidence_locations"]
        )
        assert persisted_v2_state["current_evidence_locations"][0]["path"] in (
            v2_site / "explorer-data.js"
        ).read_text(encoding="utf-8")

    material_fragment = tmp_path / "production-control.v1.json"
    material_fragment.write_text(
        (
            REPOSITORY / "architecture-explorer/candidates/production-control.v1.json"
        ).read_text(encoding="utf-8")
        + "\n",
        encoding="utf-8",
    )
    material_input_args = list(build_args)
    for option in (
        "--node-review-decision",
        "--node-review-source",
        "--node-review-state",
    ):
        option_index = material_input_args.index(option)
        del material_input_args[option_index : option_index + 2]
    material_fragment_index = material_input_args.index(
        str(REPOSITORY / "architecture-explorer/candidates/production-control.v1.json")
    )
    material_input_args[material_fragment_index] = str(material_fragment)
    output_option = material_input_args.index("--output-directory")
    material_input_args[output_option + 1] = "output/material-input-site"
    assert review_main(material_input_args) == 0

    historical_state = repository / "output/historical-node-review-state.json"
    historical_state_args = [
        "update-node-review-state",
        "--repository", str(repository),
        "--explorer-data", str(
            repository / "output/material-input-site/explorer-data.json"
        ),
        "--node-review-decision", str(decision_path),
        "--node-review-source", str(source_path),
        "--node-review-state", "output/historical-node-review-state.json",
        "--assessed-at", "2026-11-12T00:02:00Z",
    ]
    assert _review_main_with_test_policy(
        historical_state_args,
        node_review_trust_policy=policy,
    ) == 0
    persisted_history = json.loads(historical_state.read_text(encoding="utf-8"))
    assert persisted_history["state"] == "needs-review"
    assert persisted_history["continuity"] == "material-change"

    historical_build_args = list(build_args)
    historical_fragment_index = historical_build_args.index(
        str(REPOSITORY / "architecture-explorer/candidates/production-control.v1.json")
    )
    historical_build_args[historical_fragment_index] = str(material_fragment)
    historical_state_option = historical_build_args.index("--node-review-state")
    historical_build_args[historical_state_option + 1] = str(historical_state)
    historical_output_option = historical_build_args.index("--output-directory")
    historical_build_args[historical_output_option + 1] = "output/historical-site"
    assert _review_main_with_test_policy(
        historical_build_args,
        node_review_trust_policy=policy,
    ) == 0
    historical_site = repository / "output/historical-site"
    historical_data = json.loads(
        (historical_site / "explorer-data.json").read_text(encoding="utf-8")
    )
    expected_history = (
        "Historical · Approved"
        if decision_result == "APPROVED"
        else "Historical · Rejected"
    )
    assert _projected_node_review(historical_data)["projection"] == expected_history
    assert expected_history in (
        historical_site / "explorer-data.js"
    ).read_text(encoding="utf-8")

    tampered_source = json.loads(source_path.read_text(encoding="utf-8"))
    tampered_source["permission"]["permission"] = "write"
    source_path.write_text(
        json.dumps(tampered_source, ensure_ascii=False),
        encoding="utf-8",
    )
    tampered_decision = json.loads(decision_path.read_text(encoding="utf-8"))
    tampered_decision["source_receipt_sha256"] = _canonical_sha256(tampered_source)
    decision_path.write_text(
        json.dumps(tampered_decision, ensure_ascii=False),
        encoding="utf-8",
    )
    with pytest.raises(ExplorerInputError, match="untrusted"):
        _review_main_with_test_policy(
            historical_build_args,
            node_review_trust_policy=policy,
        )

    assert scan_calls == (10 if decision_result == "APPROVED" else 8)
