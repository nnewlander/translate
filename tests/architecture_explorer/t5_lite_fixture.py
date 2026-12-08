from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

from booktrans.architecture_explorer.candidate_scanner import AUXILIARY_TEST_FILES, PRODUCTION_FILES


PROJECT = Path(__file__).resolve().parents[2]


def git(repository: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repository), *args], check=True, capture_output=True)


def git_output(repository: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repository), *args],
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def commit(repository: Path, message: str) -> None:
    git(repository, "add", ".")
    git(
        repository,
        "-c", "user.name=Architecture Explorer Test",
        "-c", "user.email=explorer-test@example.invalid",
        "-c", "commit.gpgSign=false",
        "-c", "core.hooksPath=NUL",
        "commit", "--quiet", "-m", message,
    )


def create_source_repository(root: Path) -> Path:
    repository = root / "source"
    repository.mkdir()
    for relative in (*PRODUCTION_FILES, *AUXILIARY_TEST_FILES):
        destination = repository / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROJECT / relative, destination)
    (repository / ".gitignore").write_text("output/\n", encoding="utf-8")
    git(repository, "init", "--quiet")
    commit(repository, "fixture")
    return repository


def historical_candidate_bytes(path: Path) -> bytes:
    # Replay the Git snapshot preceding the local knowledge-data integration.
    baseline = "9daeebd56d770d422d65a7586c6a2bc0f7137839"
    return subprocess.check_output(
        ["git", "show", f"{baseline}:{path.relative_to(PROJECT).as_posix()}"], cwd=PROJECT
    )


def historical_candidate(path: Path) -> dict:
    return json.loads(historical_candidate_bytes(path))


__all__ = [
    "commit", "create_source_repository", "git", "git_output",
    "historical_candidate", "historical_candidate_bytes",
]
