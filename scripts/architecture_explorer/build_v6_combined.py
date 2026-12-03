"""Rebuild both V6 entries from a clean checkout and verified historical batches."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from shutil import copytree
import subprocess
import sys

from booktrans.architecture_explorer.batch_import import read_published_review_batch
from booktrans.architecture_explorer.candidate_fragments import authoritative_candidate_fragment_paths
from booktrans.architecture_explorer.generator import validate_cli_output_path
from booktrans.architecture_explorer.node_review_v2_continuity import update_node_review_v2_state
from booktrans.architecture_explorer.relationship_review import stable_review_object_key, update_relationship_review_state
from booktrans.architecture_explorer.view_definitions import discover_view_definition_paths


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def hashes(root, pattern="*"):
    return {
        path.relative_to(root).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob(pattern)) if path.is_file()
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Fresh repository-relative output directory")
    parser.add_argument("--assessed-at", help="Reuse the State assessment time from an earlier build")
    options = parser.parse_args()
    output = options.output
    root = Path.cwd()

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    if git("status", "--porcelain"):
        parser.error("The combined build requires a clean checkout")
    out = validate_cli_output_path(root, output, directory=True)
    out.mkdir(parents=True, exist_ok=False)
    project = Path("architecture-explorer")
    reviews = project / "reviews"
    formal_state = Path("output/architecture-explorer/t5-lite/review-state.v1.json")
    build = [sys.executable, "scripts/architecture_explorer/generate_reviewed_relationship.py", "build"]
    args = [
        "--repository", ".",
        "--snapshot", str(reviews / "t113/evidence/build-snapshot.json"),
        "--mapping", str(project / "modules.json"),
        "--candidate", str(project / "review-inputs/supervisor-worker-857a4b8.json"),
        "--review-mapping", str(reviews / "supervisor-worker.v1.json"),
        "--review-source", str(reviews / "supervisor-worker.source.v1.json"),
        "--review-state", str(formal_state),
        "--navigation", str(project / "navigation.v1.json"),
    ]
    candidate_paths = [
        path.as_posix() for folder in ("candidates", "recursive-candidates")
        for path in (project / folder).rglob("*.json")
    ]
    for path in authoritative_candidate_fragment_paths(candidate_paths):
        args.extend(["--candidate-fragment", path])
    for path in discover_view_definition_paths(root):
        args.extend(["--view-definition", str(path.relative_to(root))])
    commands = [
        build + args + ["--web-assets", str(project / "web"), "--output-directory", str(output / "source")],
    ]
    subprocess.run(commands[-1], check=True)
    explorer = read(out / "source/explorer-data.json")
    revision = git("rev-parse", "HEAD")
    snapshot = explorer["source_facts"]["source_snapshot"]
    if snapshot["revision"] != revision or snapshot["worktree"]["state"] != "clean":
        raise RuntimeError("The review State refresh requires the exact clean build snapshot")

    node_definitions, relationship_definitions = {}, {}
    approved = {}
    selected_comments = {}
    batch_paths = []
    assessed_at = options.assessed_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
    archives = ["t84", "t113", "t116", "t117", "t118"]
    if (reviews / "t116-r2").is_dir():
        archives.append("t116-r2")
    for ticket in archives:
        archive = reviews / ticket
        source = archive / "published"
        destination = out / "state" / ticket
        original = hashes(source)
        copytree(source, destination)
        records, policy = read_published_review_batch(destination)
        definitions = {}
        for name, destination_index in (
            ("node-definitions", node_definitions),
            ("relationship-definitions", relationship_definitions),
        ):
            path = archive / "definitions" / f"{name}.json"
            if not path.is_file():
                continue
            for definition in read(path)["definitions"]:
                key = stable_review_object_key(definition["object_key"])
                if key in definitions:
                    raise RuntimeError(f"Duplicate definition within {ticket}: {key}")
                definitions[key] = definition
                destination_index.setdefault(key, definition)
        for key, record in records.items():
            path = record.directory / "state.json"
            if os.name == "nt":
                path = Path("\\\\?\\" + str(path.resolve()))
            node = key in node_definitions
            update = update_node_review_v2_state if node else update_relationship_review_state
            value = update(
                explorer, definitions[key], read(record.directory / "decision.json"),
                read(record.directory / "source.json"), path,
                assessed_at=assessed_at, trust_policy=policy,
            )
            comment_id = record.source["comment"]["id"]
            if comment_id > selected_comments.get(key, 0):
                selected_comments[key] = comment_id
                index = node_definitions if node else relationship_definitions
                index[key] = definitions[key]
                approved[key] = {"batch": ticket, "state": value["state"], "continuity": value["continuity"]}
        derived = hashes(destination)
        if {k: v for k, v in original.items() if not k.endswith("/state.json")} != {
            k: v for k, v in derived.items() if not k.endswith("/state.json")
        } or hashes(source) != original:
            raise RuntimeError(f"Immutable trusted input changed: {ticket}")
        read_published_review_batch(destination)
        batch_paths.append(destination.relative_to(root))

    for name, index, schema in (
        ("node", node_definitions, "architecture-explorer.node-review-definitions.v1"),
        ("relationship", relationship_definitions, "architecture-explorer.relationship-review-definitions.v1"),
    ):
        path = output / f"{name}-definitions.json"
        write(path, {"schema": schema, "definitions": list(index.values())})
        args.extend([f"--{name}-review-definitions", str(path)])
    for path in batch_paths:
        args.extend(["--review-batch-directory", str(path)])
    commands.extend([
        build + args + ["--web-assets", str(project / "web"), "--output-directory", str(output / "standalone")],
        [sys.executable, "-m", "booktrans.architecture_explorer.v5", "bundle",
         "--output-directory", str(output / "bundle"), "--translate-build-args", *args],
    ])
    for command in commands[1:]:
        subprocess.run(command, check=True)
    write(out / "provenance.json", {
        "revision": revision, "tree": git("rev-parse", "HEAD^{tree}"),
        "assessed_at": assessed_at, "commands": commands, "inputs": hashes(project),
        "formal_review_state_sha256": sha256(formal_state.read_bytes()).hexdigest(),
        "review_state": approved,
        "derived_inputs": hashes(out / "state"), "standalone": hashes(out / "standalone"),
        "bundle": hashes(out / "bundle"),
    })


if __name__ == "__main__":
    main()
