from __future__ import annotations

import argparse
import hashlib
from html import escape
from itertools import pairwise
import json
from math import hypot
from pathlib import Path, PurePosixPath
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt, ValidationError, model_validator

from .candidate_fragments import RECURSIVE_CANDIDATE_FRAGMENT_SCHEMA, apply_candidate_fragments
from .generator import (
    GARDEN_BACKGROUND_ASSETS, PROJECT_INK_STYLESHEET,
    ExplorerInputError, validate_cli_output_path, write_site,
)
from .review_cli import main as build_reviewed_site
from .view_definitions import apply_view_definitions


def _document(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ExplorerInputError(f"{path.name} must contain a JSON object")
    return data


_Coordinate = Annotated[float, Field(ge=0)]
_Point = tuple[_Coordinate, _Coordinate]
_Polyline = Annotated[list[_Point], Field(min_length=2)]


class _GardenGeometry(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")


class _GardenZone(_GardenGeometry):
    x: _Coordinate
    y: _Coordinate
    width: PositiveFloat
    height: PositiveFloat
    tint: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]


class _GardenRoute(_GardenGeometry):
    points: _Polyline
    label: _Point
    wrap: PositiveInt | None = None
    font_size: PositiveInt | None = None

    @model_validator(mode="after")
    def validate_label_anchor(self) -> Self:
        x, y = self.label
        tolerance = 0.01  # The approved coordinates are rounded to .001 board units.
        for (x0, y0), (x1, y1) in pairwise(self.points):
            length = hypot(x1 - x0, y1 - y0)
            if not length:
                continue
            ux, uy = (x1 - x0) / length, (y1 - y0) / length
            along = (x - x0) * ux + (y - y0) * uy
            distance = abs((x - x0) * uy - (y - y0) * ux)
            if -tolerance <= along <= length + tolerance and distance <= tolerance:
                return self
        raise ValueError("label must lie on its relationship route")


class _GardenTrunk(_GardenGeometry):
    points: _Polyline
    relationships: Annotated[list[str], Field(min_length=2)]


class _GardenLayout(_GardenGeometry):
    size: tuple[PositiveFloat, PositiveFloat]
    zones: list[_GardenZone] = Field(default_factory=list)
    nodes: list[tuple[str, _Point]] = Field(default_factory=list)
    routes: list[tuple[str, _GardenRoute]] = Field(default_factory=list)
    trunks: list[_GardenTrunk] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_board_extents(self) -> Self:
        width, height = self.size
        geometry = [
            *((node_id, [position]) for node_id, position in self.nodes),
            *((relation_id, [route.label, *route.points]) for relation_id, route in self.routes),
            *(("shared trunk", trunk.points) for trunk in self.trunks),
            *(("zone", [(zone.x + zone.width, zone.y + zone.height)]) for zone in self.zones),
        ]
        for name, points in geometry:
            if any(x > width or y > height for x, y in points):
                raise ValueError(f"{name} geometry lies outside the declared garden size")
        return self


def _garden_layout(directory: Path) -> dict[str, Any]:
    path = directory / "garden.json"
    if not path.is_file():
        return {}
    try:
        layout = _GardenLayout.model_validate_json(path.read_text(encoding="utf-8"), strict=True)
    except ValidationError as error:
        raise ExplorerInputError(f"{path.name}: {error}") from error
    return layout.model_dump(mode="json", exclude_unset=True, exclude_none=True)


ITS_DANGEROUS = Path(__file__).resolve().parents[3] / "architecture-explorer/projects/itsdangerous"


_REVIEW_FIELDS = frozenset({
    "review", "review_detail", "review_decision", "review_projection",
    "node_review_projection", "approved_scope",
})


def _check_candidate_scope(value: Any, project: dict[str, Any], location: str) -> None:
    if isinstance(value, list):
        for index, item in enumerate(value):
            _check_candidate_scope(item, project, f"{location}[{index}]")
    if not isinstance(value, dict):
        return
    if "project_id" in value and value["project_id"] != project["id"]:
        raise ExplorerInputError(f"{location}: project ownership mismatch (expected {project['id']})")
    if "revision" in value and value["revision"] != project["revision"]:
        raise ExplorerInputError(f"{location}: source snapshot mismatch (expected {project['revision']})")
    review_fields = _REVIEW_FIELDS.intersection(value)
    if review_fields:
        raise ExplorerInputError(f"{location}: self-reported review field {min(review_fields)}")
    if "review_status" in value and value["review_status"] != "candidate":
        raise ExplorerInputError(f"{location}: self-reported review status; objects must remain candidate")
    for field, item in value.items():
        _check_candidate_scope(item, project, f"{location}.{field}")


def _scoped_document(directory: Path, name: str, project: dict[str, Any]) -> dict[str, Any]:
    data = _document(directory / name)
    if data.get("project_id") != project["id"]:
        raise ExplorerInputError(f"{name}: project ownership mismatch (expected {project['id']})")
    if data.get("revision") != project["revision"]:
        raise ExplorerInputError(f"{name}: source snapshot mismatch (expected {project['revision']})")
    _check_candidate_scope(data, project, name)
    return data


def _source_facts(directory: Path, project: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    files: dict[str, tuple[list[str], dict[str, Any]]] = {}
    snapshot = (directory / "snapshot").resolve()
    if not snapshot.is_relative_to(directory.resolve()):
        raise ExplorerInputError("Source snapshot must stay inside its project directory")
    for path, expected_blob in project["source_files"].items():
        relative = PurePosixPath(path)
        if (
            relative.is_absolute() or ".." in relative.parts or relative.as_posix() != path
            or "\\" in path or ":" in path
        ):
            raise ExplorerInputError(f"Invalid repository-relative Evidence path: {path}")
        file = (snapshot / path).resolve()
        if not file.is_relative_to(snapshot):
            raise ExplorerInputError(f"Evidence path escapes its project snapshot: {path}")
        raw = file.read_bytes()
        actual_blob = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
        if actual_blob != expected_blob:
            raise ExplorerInputError(f"Source snapshot blob mismatch: {path}")
        files[path] = (
            raw.decode("utf-8").splitlines(),
            {"path": path, "direct_imports": [], "entries": []},
        )
    for item in evidence["records"]:
        identity = item["id"]
        path = item["path"]
        if path not in files:
            raise ExplorerInputError(f"Evidence {identity} has no source in this project snapshot: {path}")
        lines, module = files[path]
        start, end = item["line_start"], item["line_end"]
        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(lines):
            raise ExplorerInputError(f"Evidence {identity} has an invalid source line range: {path}")
        module["entries"].append({
            "kind": "source_excerpt",
            "evidence": {
                "evidence_id": identity,
                "evidence_kind": "source_excerpt",
                "path": path,
                "symbol": item["symbol"],
                "current_location": {"line_start": start, "line_end": end},
                "snippet": "\n".join(lines[start - 1:end]),
                "project_id": project["id"],
                "revision": project["revision"],
            },
        })
    return {
        "source_snapshot": {"revision": project["revision"]},
        "modules": [module for _, module in files.values()],
        "powershell_scripts": [],
        "python_definition_index": {"files": []},
        "python_call_facts": {"files": []},
    }


def build_candidate_site(
    directory: Path, output: Path, web_assets: Path,
    *, trusted_project: dict[str, Any], selector: bool = False,
) -> None:
    """Build one candidate-only project with Evidence bound to its source snapshot."""
    project = _document(directory / "project.json")
    for field in ("id", "name", "revision", "root_view_id"):
        if not isinstance(project.get(field), str) or not project[field].strip():
            raise ExplorerInputError(f"Project needs a non-empty {field}")
    if any(project[field] != trusted_project[field] for field in ("id", "name")):
        raise ExplorerInputError(f"Project ownership mismatch (expected {trusted_project['id']})")
    if any(project.get(field) != trusted_project[field] for field in ("revision", "source_files")):
        raise ExplorerInputError(f"{project['id']}: pinned source snapshot mismatch")
    if not re.fullmatch(r"[0-9a-f]{40}", project["revision"]):
        raise ExplorerInputError("Project source snapshot requires a full commit SHA")
    fragment = _scoped_document(directory, "candidate.json", project)
    views = _scoped_document(directory, "views.json", project)
    evidence = _scoped_document(directory, "evidence.json", project)
    if fragment.get("schema") != RECURSIVE_CANDIDATE_FRAGMENT_SCHEMA or "scope_node_id" in fragment:
        raise ExplorerInputError("Candidate project requires a root Candidate Fragment")
    data = {
        "project": {"id": project["id"], "name": project["name"]},
        "project_page": {
            "candidate_only": True,
            "presentation": {},
            "garden_layout": _garden_layout(directory),
            **({"selector_href": "../index.html"} if selector else {}),
        },
        "snapshot": {"revision": project["revision"]},
        "architecture": {"modules": [], "relationships": []},
        "navigation": {
            "root": {"id": project["root_view_id"], "name": project["name"], "explicit": True},
            "drilldowns": [],
        },
        "source_facts": _source_facts(directory, project, evidence),
    }
    data = apply_candidate_fragments(data, [fragment], allow_root_fragment=True)
    data = apply_view_definitions(data, views)
    if output.exists() or output.is_symlink():
        raise ExplorerInputError(f"Candidate site requires a fresh output directory: {output}")
    write_site(data, output, web_assets)


def build_bundle(
    repository: Path, manifest_path: Path, candidate_project: Path, output: Path, web_assets: Path,
    *, translate_build_args: list[str], trusted_project: dict[str, Any],
) -> None:
    """Generate each project through its authoritative build entry point."""
    entries = _document(manifest_path)["projects"]
    by_id = {entry["id"]: entry for entry in entries}
    if len(entries) != 2 or set(by_id) != {"translate", "itsdangerous"}:
        raise ExplorerInputError("Project selector needs exactly translate and itsdangerous")
    for field in ("id", "name"):
        if trusted_project.get(field) != by_id["itsdangerous"][field]:
            raise ExplorerInputError(f"itsdangerous selector project {field} mismatch")
    repository = repository.resolve()
    output = validate_cli_output_path(
        repository, output, directory=True, inputs=(manifest_path, candidate_project, web_assets),
    )
    if output.exists() or output.is_symlink():
        raise ExplorerInputError(f"Bundle requires a fresh output directory: {output}")

    cards = "\n".join(
        f'<a class="project-card" href="{entry["id"]}/index.html" data-project-id="{entry["id"]}">'
        f'<h2>{escape(entry["name"])}</h2><p>{escape(entry["description"])}</p>'
        '<span aria-hidden="true">→</span></a>'
        for entry in entries
    )
    template = (manifest_path.parent / "project-selector.html").read_text(encoding="utf-8")
    translate = by_id["translate"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".v5-", dir=output.parent) as temporary:
        staged = Path(temporary) / "site"
        build_candidate_site(
            candidate_project, staged / "itsdangerous", web_assets,
            trusted_project=trusted_project, selector=True,
        )
        if build_reviewed_site(
            [
                "build", *translate_build_args, "--repository", str(repository),
                "--web-assets", str(web_assets),
                "--output-directory", str((staged / "translate").relative_to(repository)),
            ],
            site_metadata={
                "project": {field: translate[field] for field in ("id", "name")},
                "project_page": {
                    "selector_href": "../index.html",
                    "presentation": translate["presentation"],
                    "garden_layout": _garden_layout(manifest_path.parent / "translate"),
                },
            },
        ) != 0:
            raise ExplorerInputError("Original translate reviewed relationship build failed")
        (staged / "index.html").write_text(template.replace("{{projects}}", cards), encoding="utf-8")
        shutil.copyfile(staged / "translate" / PROJECT_INK_STYLESHEET, staged / PROJECT_INK_STYLESHEET)
        staged.rename(output)
    print(f"site={output / 'index.html'}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Architecture Explorer V5 offline sites")
    subcommands = parser.add_subparsers(dest="command", required=True)
    candidate = subcommands.add_parser("build-candidate")
    candidate.add_argument("--project-directory", type=Path, required=True)
    candidate.add_argument("--output-directory", type=Path, required=True)
    candidate.add_argument("--web-assets", type=Path, default=Path("architecture-explorer/web"))
    bundle = subcommands.add_parser("bundle")
    bundle.add_argument("--repository", type=Path, default=Path.cwd())
    bundle.add_argument("--output-directory", type=Path, required=True)
    bundle.add_argument("--manifest", type=Path, default=Path("architecture-explorer/projects/selector.json"))
    bundle.add_argument("--candidate-project", type=Path, default=ITS_DANGEROUS)
    bundle.add_argument("--web-assets", type=Path, default=Path("architecture-explorer/web"))
    bundle.add_argument("--translate-build-args", nargs=argparse.REMAINDER, required=True,
                        help="original reviewed build options after this flag")
    args = parser.parse_args()
    try:
        trusted_project = _document(ITS_DANGEROUS / "project.json")
        if args.command == "build-candidate":
            output = validate_cli_output_path(
                Path.cwd(), args.output_directory, directory=True,
                inputs=(args.project_directory, args.web_assets),
                output_files=(
                    "explorer-data.json", "explorer-data.js", "index.html",
                    "t4-state.js", "app.js", "styles.css", PROJECT_INK_STYLESHEET, *GARDEN_BACKGROUND_ASSETS,
                ),
            )
            build_candidate_site(
                args.project_directory, output, args.web_assets,
                trusted_project=trusted_project,
            )
        else:
            build_bundle(
                args.repository, args.manifest, args.candidate_project, args.output_directory, args.web_assets,
                translate_build_args=args.translate_build_args, trusted_project=trusted_project,
            )
    except (ExplorerInputError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Architecture Explorer V5: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
