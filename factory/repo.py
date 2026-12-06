"""Repository handling: clone, per-task worktrees at the base commit, patch derivation, novelty."""

from __future__ import annotations

import ast
import shutil
import subprocess
from pathlib import Path

from .records import Edit


def git(cwd: Path, *args: str, check: bool = True) -> str:
    proc = subprocess.run(["git", "-c", "core.autocrlf=false", *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def ensure_clone(url: str, dest: Path, base_commit: str) -> Path:
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "-c", "core.autocrlf=false", "clone", "-q", url, str(dest)], check=True)
        git(dest, "config", "core.autocrlf", "false")
    git(dest, "fetch", "-q", "origin")
    git(dest, "cat-file", "-e", f"{base_commit}^{{commit}}")
    return dest


def worktree(clone: Path, base_commit: str, dest: Path) -> Path:
    if dest.exists():
        git(clone, "worktree", "remove", "--force", str(dest), check=False)
        shutil.rmtree(dest, ignore_errors=True)
    git(clone, "worktree", "prune")
    git(clone, "worktree", "add", "-q", "--detach", str(dest), base_commit)
    return dest


def apply_edits(tree: Path, edits: list[Edit], allowed_prefix: str) -> None:
    """Apply SEARCH/REPLACE blocks. Each SEARCH must match exactly once."""
    for e in edits:
        if not e.file.startswith(allowed_prefix):
            raise ValueError(f"edit outside {allowed_prefix}: {e.file} (solutions may not touch tests)")
        path = tree / e.file
        text = path.read_bytes().decode("utf-8")
        n = text.count(e.search)
        if n != 1:
            raise ValueError(f"SEARCH block matched {n} times in {e.file}:\n{e.search[:200]}")
        path.write_bytes(text.replace(e.search, e.replace, 1).encode("utf-8"))
        if path.suffix == ".py":
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def diff(tree: Path) -> str:
    patch = git(tree, "diff", "--no-color", "--no-ext-diff")
    if not patch.strip():
        raise ValueError("edits produced an empty patch")
    return patch


def changed_files(tree: Path) -> list[str]:
    return [f for f in git(tree, "diff", "--name-only").splitlines() if f]


def novelty(clone: Path, base_commit: str, identifiers: list[str]) -> dict[str, dict[str, bool]]:
    """Check each novel identifier is absent at the base commit and on upstream main."""
    refs = {"base": base_commit, "upstream_main": "origin/HEAD"}
    report: dict[str, dict[str, bool]] = {}
    for ident in identifiers:
        report[ident] = {}
        for label, ref in refs.items():
            out = git(clone, "grep", "-F", "-l", ident, ref, "--", "src", check=False)
            report[ident][label] = bool(out.strip())
    return report
