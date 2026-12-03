from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

import pytest

from tests.architecture_explorer.test_v4_checkpoint_release_content import reviewed_build_args
from tests.architecture_explorer.test_v5_projects import REPOSITORY, exercise_chrome


TARGET = "release-membership-derivation"
QA = f"candidate-collaboration:checkpoint-final-qa-evidence-to-{TARGET}"
DEBT = f"candidate-collaboration:batch-release-debt-reconciliation-to-{TARGET}"


def make_pruning_fixture(site: Path, fixture: Path) -> None:
    shutil.copytree(site, fixture)
    translate = fixture / "translate" if (fixture / "translate").is_dir() else fixture
    data = json.loads((translate / "explorer-data.json").read_text(encoding="utf-8"))
    projection = data["view_projection"]
    perspectives = projection["perspective_index"]
    flow = perspectives["data-flow"]

    perspectives["test-single"] = {
        **flow, "id": "test-single", "display_name": "测试 · 保留最终 QA",
        "relationship_ids": [key for key in flow["relationship_ids"] if key != DEBT],
    }
    perspectives["test-zero"] = {
        **flow, "id": "test-zero", "display_name": "测试 · 移除共享组",
        "relationship_ids": [key for key in flow["relationship_ids"] if key not in {QA, DEBT}],
    }
    # With no scoped View for this target, its default global action opens Node detail.
    perspectives["test-single-detail"] = {
        **perspectives["test-single"], "id": "test-single-detail", "display_name": "测试 · 查看发布节点详情",
        "view_ids": [key for key in flow["view_ids"] if projection["view_index"][key]["scope_node_id"] != TARGET],
    }
    garden = data["project_page"]["garden_layout"]
    trunk = next(item for item in garden["trunks"] if item["relationships"] == [QA, DEBT])
    third = "test-third-release-relationship"
    trunk["relationships"].append(third)
    garden["routes"].append([third, {
        "points": [[3811, 233], [3950, 233], trunk["points"][0]], "label": [4060, 536.5],
    }])
    projection["relationship_index"][third] = {
        **projection["relationship_index"][QA], "id": third,
        "source_node_id": "checkpoint-raw-artifacts", "name": "测试 · 第三条发布关系",
    }
    perspectives["test-three"] = {
        **flow, "id": "test-three", "display_name": "测试 · 三条共享关系",
        "relationship_ids": [*flow["relationship_ids"], third],
    }
    # Reuse the independent reviewer's two disjoint groups at the same target.
    extra_members = []
    for suffix, source, points, label in (
        ("qa", "checkpoint-final-qa-evidence", [[3747, 541], [3747, 490], [4180, 490], [4190, 795]], [3950, 490]),
        ("raw", "checkpoint-raw-artifacts", [[3811, 233], [4200, 233], [4190, 795]], [4030, 233]),
    ):
        key = f"test-release-trunk-{suffix}"
        extra_members.append(key)
        garden["routes"].append([key, {"points": points, "label": label}])
        projection["relationship_index"][key] = {
            **projection["relationship_index"][QA], "id": key, "source_node_id": source, "name": key,
        }
    garden["trunks"].append({"points": [[4190, 795], [4262, 795]], "relationships": extra_members})
    perspectives["test-parallel-trunks"] = {
        **flow, "id": "test-parallel-trunks", "display_name": "测试 · 同目标共享主干",
        "relationship_ids": [*flow["relationship_ids"], *extra_members],
    }
    (translate / "explorer-data.js").write_text(
        f"window.ARCHITECTURE_EXPLORER_DATA = {json.dumps(data, ensure_ascii=False)};\n",
        encoding="utf-8",
    )


@pytest.mark.parametrize("entry", ["reviewed", "bundle"])
def test_garden_pruning_preserves_exact_evidence_through_real_entry(tmp_path, entry):
    output = Path("output/architecture-explorer/v6-garden-tests") / uuid4().hex
    args = reviewed_build_args()
    if entry == "reviewed":
        command = [
            "scripts/architecture_explorer/generate_reviewed_relationship.py", "build",
            "--web-assets", str(REPOSITORY / "architecture-explorer/web"),
            "--output-directory", str(output), *args,
        ]
    else:
        command = [
            "-m", "booktrans.architecture_explorer.v5", "bundle",
            "--output-directory", str(output), "--translate-build-args", *args,
        ]
    build = subprocess.run(
        [sys.executable, *command], cwd=REPOSITORY, capture_output=True,
        text=True, encoding="utf-8", check=False,
    )
    assert build.returncode == 0, build.stderr or build.stdout

    fixture = tmp_path / "site"
    make_pruning_fixture(REPOSITORY / output, fixture)
    evidence = exercise_chrome(fixture, tmp_path, "v6-garden-pruning")
    assert [item["width"] for item in evidence["observations"]] == [1440, 428]
