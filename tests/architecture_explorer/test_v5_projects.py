from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from uuid import uuid4

import pytest

from booktrans.architecture_explorer.v5 import build_bundle
from tests.architecture_explorer.test_t7_top_level_graph import _desktop_browser
from tests.architecture_explorer.test_v4_checkpoint_release_content import reviewed_build_args


REPOSITORY = Path(__file__).resolve().parents[2]
PROJECT = REPOSITORY / "architecture-explorer/projects/itsdangerous"
REVISION = "096c8d42545d3b68ea21a4f890fb2b2d8979c0bd"


def test_itsdangerous_build_projects_candidate_navigation_and_pinned_evidence(tmp_path):
    output = tmp_path / "itsdangerous"
    build = subprocess.run(
        [
            sys.executable, "-m", "booktrans.architecture_explorer.v5",
            "build-candidate", "--project-directory", str(PROJECT),
            "--output-directory", str(output),
        ],
        cwd=REPOSITORY,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert build.returncode == 0, build.stderr
    data = json.loads((output / "explorer-data.json").read_text(encoding="utf-8"))
    projection = data["view_projection"]
    assert projection["project"] == {"id": "itsdangerous", "name": "ItsDangerous 2.2.0"}
    assert data["snapshot"]["revision"] == REVISION
    views = projection["view_index"]
    root = views[projection["root_view_id"]]
    serializer = next(item for item in root["appearances"] if item["node_id"] == "serializer")
    serializer_view = views[serializer["primary_action"]["target_view_id"]]
    signer = next(item for item in serializer_view["appearances"] if item["node_id"] == "signer")
    assert views[signer["primary_action"]["target_view_id"]]["scope_node_id"] == "signer"
    relation = projection["relationship_index"]["serializer-signs-with-signer"]
    assert relation["review"]["result"] == "Pending"
    assert relation["review"]["approved_scope"] == []
    evidence = projection["evidence_index"][relation["evidence_ids"][0]]["fact"]["evidence"]
    assert evidence["path"] == "src/itsdangerous/serializer.py"
    assert (evidence["current_location"]["line_start"], evidence["current_location"]["line_end"]) == (311, 318)
    assert "self.make_signer(salt).sign(payload)" in evidence["snippet"]
    assert (output / "app.js").read_bytes() == (REPOSITORY / "architecture-explorer/web/app.js").read_bytes()



def exercise_chrome(output, tmp_path, scenario):
    _, chrome = _desktop_browser()
    evidence_path = tmp_path / "offline-browser.json"
    browser = subprocess.run(
        [
            "node", str(REPOSITORY / "tests/architecture_explorer/t7_continuous_resize.cjs"),
            str(chrome), (output / "index.html").as_uri(), str(tmp_path / "chrome"),
            str(evidence_path), scenario,
        ],
        cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8",
        errors="replace", check=False, timeout=90,
    )
    assert browser.returncode == 0, browser.stderr or browser.stdout
    return json.loads(evidence_path.read_text(encoding="utf-8"))


def test_both_real_sites_open_global_evidence_offline(tmp_path):
    output = Path("output/architecture-explorer/v5-tests") / uuid4().hex
    build = subprocess.run(
        [
            sys.executable, "-m", "booktrans.architecture_explorer.v5",
            "bundle", "--output-directory", str(output),
            "--translate-build-args", *reviewed_build_args(),
        ],
        cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert build.returncode == 0, build.stderr
    output = REPOSITORY / output
    assert (output / "translate/app.js").read_bytes() == (output / "itsdangerous/app.js").read_bytes()
    evidence = exercise_chrome(output, tmp_path, "v5-offline-projects")
    assert evidence["offline"] is True
    assert [(step["project"], step["width"]) for step in evidence["projects"]] == [
        ("translate", 1440), ("itsdangerous", 1440),
        ("translate", 960), ("itsdangerous", 960),
        ("translate", 480), ("itsdangerous", 480),
    ]



@pytest.mark.parametrize(("filename", "mutate", "reason"), [
    ("candidate.json", lambda data: data.update(project_id="translate"), "project ownership mismatch"),
    ("candidate.json", lambda data: data["nodes"][0].update(evidence_ids=["absent"]), "unknown source evidence: absent"),
    ("evidence.json", lambda data: data.update(revision="0" * 40), "source snapshot mismatch"),
    ("candidate.json", lambda data: data["relationships"][0].update(review_status="APPROVED"), "must remain candidate"),
    ("candidate.json", lambda data: data["nodes"][0].update(review={"result": "APPROVED"}), "self-reported review"),
    ("evidence.json", lambda data: data["records"][0].update(project_id="translate"), "project ownership mismatch"),
])
def test_invalid_project_inputs_fail_before_writing_a_site(tmp_path, filename, mutate, reason):
    project = tmp_path / "project"
    shutil.copytree(PROJECT, project)
    document = project / filename
    data = json.loads(document.read_text(encoding="utf-8"))
    mutate(data)
    document.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "invalid-site"

    result = subprocess.run(
        [
            sys.executable, "-m", "booktrans.architecture_explorer.v5", "build-candidate",
            "--project-directory", str(project), "--output-directory", str(output),
        ],
        cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8", check=False,
    )

    assert result.returncode == 1, result.stderr
    assert reason in result.stderr
    assert not output.exists()



@pytest.fixture
def colliding_project(tmp_path):
    """Two projects deliberately share Node, View, Relationship and Evidence IDs."""
    directory = tmp_path / "collision"
    path = "fixture/observations.py"
    source = directory / "snapshot" / path
    source.parent.mkdir(parents=True)
    raw = b"def normalize(value):\n    return value.strip()\n"
    source.write_bytes(raw)
    blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    evidence_id = "evidence:sha256:1eddc71f14cd226542bc4e6da258d6522db36cb9d5d2106052f10605022c851a"
    relation_id = "relationship:production-control:launches:translation-execution"
    revision = "1" * 40
    scope = {"project_id": "itsdangerous", "revision": revision}
    node_a, node_b = "production-control", "worker-launch-boundary"
    documents = {
        "project": {
            "id": "itsdangerous", "name": "ItsDangerous 2.2.0", "revision": revision,
            "root_view_id": "top-level", "source_files": {path: blob},
        },
        "candidate": {
            **scope, "schema": "architecture-explorer.candidate-fragment.v2",
            "nodes": [
                {
                    "id": identity, "name": name, "node_type": "component",
                    "professional_description": name, "plain_explanation": name,
                    "review_status": "candidate", "evidence_ids": [evidence_id],
                }
                for identity, name in [(node_a, "Collision scope"), (node_b, "Collision leaf")]
            ],
            "relationships": [{
                "id": relation_id, "name": "Collision relationship",
                "source_node_id": node_a, "target_node_id": node_b,
                "semantic_family": "candidate-collaboration", "review_status": "candidate",
                "professional_description": "Candidate relationship in the isolation fixture",
                "plain_explanation": "Collision observation", "evidence_ids": [evidence_id],
            }],
        },
        "views": {
            **scope, "schema": "architecture-explorer.view-definitions.v1",
            "views": [
                {
                    "id": "top-level", "display_name": "Collision root",
                    "perspective": "responsibility", "coverage_note": "Candidate fixture",
                    "appearances": [{"node_id": node_a}], "relationship_ids": [],
                },
                {
                    "id": "production-control", "display_name": "Collision destination",
                    "scope_node_id": node_a, "perspective": "responsibility",
                    "coverage_note": "Candidate fixture",
                    "appearances": [{"node_id": node_a}, {"node_id": node_b}],
                    "relationship_ids": [relation_id],
                },
            ],
            "entry_actions": [{
                "view_id": "top-level", "node_id": node_a,
                "primary_action": {
                    "kind": "open-view", "target_view_id": "production-control",
                    "transition_kind": "decomposition", "destination_label": "Collision destination",
                },
            }],
        },
        "evidence": {
            **scope, "records": [{
                "id": evidence_id, "path": path, "symbol": "normalize", "line_start": 1, "line_end": 2,
            }],
        },
    }
    for name, data in documents.items():
        (directory / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    return directory


def test_shared_ids_resolve_locally_in_each_project(colliding_project, tmp_path):
    output = Path("output/architecture-explorer/v5-tests") / uuid4().hex
    build_bundle(
        REPOSITORY, REPOSITORY / "architecture-explorer/projects/selector.json",
        colliding_project, output, REPOSITORY / "architecture-explorer/web",
        translate_build_args=reviewed_build_args(),
        trusted_project=json.loads((colliding_project / "project.json").read_text(encoding="utf-8")),
    )
    output = REPOSITORY / output
    for project, audited_name in [("translate", "Worker 启动边界"), ("itsdangerous", "Collision leaf")]:
        data = json.loads((output / project / "explorer-data.json").read_text(encoding="utf-8"))
        projection = data["view_projection"]
        assert projection["project"]["id"] == project
        assert projection["root_view_id"] == "top-level"
        assert projection["node_index"]["worker-launch-boundary"]["name"] == audited_name
    exercise_chrome(output, tmp_path, "v5-colliding-project-ids")



def test_official_itsdangerous_build_rejects_a_self_consistent_substitute_snapshot(colliding_project, tmp_path):
    output = tmp_path / "untrusted-substitute"
    result = subprocess.run(
        [
            sys.executable, "-m", "booktrans.architecture_explorer.v5", "build-candidate",
            "--project-directory", str(colliding_project), "--output-directory", str(output),
        ],
        cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8", check=False,
    )
    assert result.returncode == 1
    assert "pinned source snapshot mismatch" in result.stderr
    assert not output.exists()
