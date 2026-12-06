"""Generation records: the contract between a generator (LLM or coding agent) and the factory.

A generator only proposes text. Everything that decides whether a task is valid is deterministic
code in the factory: applying edits, deriving the patch, deriving test lists, running containers,
mutation testing and Harbor validation.

Layout of one record (generations/<task_id>/):
    spec.toml        id, title, axis, kind, summary, novel_identifiers, difficulty
    instruction.md   the only text the evaluated AI system will see
    edits.txt        SEARCH/REPLACE blocks against the base commit (source files only)
    test_feature.py  hidden feature tests (become fail_to_pass)
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

AXES = {
    "new-type": "a new parameter type with its own parsing and validation rules",
    "param-interaction": "a rule that relates two or more parameters of one command",
    "command-dispatch": "how a group resolves, lists or routes to its subcommands",
    "error-behaviour": "a change to an existing behaviour, such as an error message",
    "help-rendering": "how --help output is organised and rendered",
    "io-utility": "a new helper for input/output or the testing utilities",
}

BLOCK_RE = re.compile(
    r"<<<<<<< SEARCH (?P<file>\S+)\n(?P<search>.*?)\n=======\n(?P<replace>.*?)\n>>>>>>> REPLACE",
    re.S,
)


@dataclass
class Edit:
    file: str
    search: str
    replace: str


@dataclass
class Record:
    id: str
    title: str
    axis: str
    kind: str  # "new-feature" | "behaviour-change"
    summary: str
    novel_identifiers: list[str]
    difficulty: str
    instruction: str
    edits: list[Edit]
    feature_test: str
    source: Path
    generator: str = "unknown"
    tags: list[str] = field(default_factory=list)

    @property
    def test_file(self) -> str:
        return f"tests/test_tf_{self.id.replace('-', '_')}.py"


def parse_edits(text: str) -> list[Edit]:
    edits = [Edit(m["file"], m["search"], m["replace"]) for m in BLOCK_RE.finditer(text)]
    if not edits:
        raise ValueError("no SEARCH/REPLACE blocks found")
    return edits


def load(path: Path) -> Record:
    spec = tomllib.loads((path / "spec.toml").read_text(encoding="utf-8"))
    if spec["axis"] not in AXES:
        raise ValueError(f"{path.name}: unknown axis {spec['axis']!r}")
    return Record(
        id=spec["id"],
        title=spec["title"],
        axis=spec["axis"],
        kind=spec.get("kind", "new-feature"),
        summary=spec["summary"].strip(),
        novel_identifiers=list(spec.get("novel_identifiers", [])),
        difficulty=spec.get("difficulty", "medium"),
        instruction=(path / "instruction.md").read_text(encoding="utf-8"),
        edits=parse_edits((path / "edits.txt").read_text(encoding="utf-8")),
        feature_test=(path / "test_feature.py").read_text(encoding="utf-8"),
        source=path,
        generator=spec.get("generator", "unknown"),
        tags=list(spec.get("tags", [])),
    )


def load_all(root: Path) -> list[Record]:
    return [load(p) for p in sorted(root.iterdir()) if (p / "spec.toml").exists()]
