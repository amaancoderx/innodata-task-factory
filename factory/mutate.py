"""Mutation testing of the reference solution.

Mutants are made only on lines the reference patch added, so a surviving mutant means the hidden
feature tests do not pin down part of the new behaviour. The factory rejects tasks whose mutation
score is below the configured threshold.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass
from pathlib import Path

OPERATORS: list[tuple[str, re.Pattern[str], str]] = [
    ("cmp-eq-flip", re.compile(r"(?<![=!<>])==(?!=)"), "!="),
    ("cmp-ne-flip", re.compile(r"!="), "=="),
    ("cmp-lt-boundary", re.compile(r"(?<![<-])<(?![<=])"), "<="),
    ("cmp-le-boundary", re.compile(r"<="), "<"),
    ("cmp-gt-boundary", re.compile(r"(?<![>-])>(?![>=])"), ">="),
    ("cmp-ge-boundary", re.compile(r">="), ">"),
    ("bool-and-or", re.compile(r"\band\b"), "or"),
    ("bool-or-and", re.compile(r"\bor\b"), "and"),
    ("const-true-false", re.compile(r"\bTrue\b"), "False"),
    ("const-false-true", re.compile(r"\bFalse\b"), "True"),
    ("in-not-in", re.compile(r"(?<!not )\bin\b(?= )"), "not in"),
    ("int-plus-one", re.compile(r"(?<![\w.])([1-9]\d*)(?![\w.])"), None),  # n -> n+1
]
IF_RE = re.compile(r"^(\s*)(if|elif|while) (.+):(\s*(#.*)?)$")
RAISE_RE = re.compile(r"^(\s*)raise\b.*$")
RETURN_RE = re.compile(r"^(\s*)return (?!None\b).+$")
STR_RE = re.compile(r"(['\"])(?:(?!\1).)*\1")


@dataclass
class Mutant:
    id: int
    file: str
    line: int
    operator: str
    before: str
    after: str
    content: str


def added_lines(patch: str) -> dict[str, list[int]]:
    out: dict[str, list[int]] = {}
    cur, new_no = None, 0
    for raw in patch.splitlines():
        if raw.startswith("+++ b/"):
            cur = raw[6:]
            out.setdefault(cur, [])
        elif raw.startswith("@@"):
            new_no = int(re.search(r"\+(\d+)", raw).group(1))
        elif cur is None:
            continue
        elif raw.startswith("+") and not raw.startswith("+++"):
            out[cur].append(new_no)
            new_no += 1
        elif raw.startswith("-"):
            continue
        else:
            new_no += 1
    return out


def _code_part(line: str) -> str:
    # Do not mutate inside string literals: blank them out when locating matches.
    return STR_RE.sub(lambda m: "_" * len(m.group(0)), line.split("#", 1)[0])


def _line_mutations(line: str) -> list[tuple[str, str]]:
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", '"""', "'''", "def ", "class ", "@", "import ", "from ")):
        return []
    muts: list[tuple[str, str]] = []
    code = _code_part(line)
    for name, pat, repl in OPERATORS:
        m = pat.search(code)
        if not m:
            continue
        r = str(int(m.group(1)) + 1) if repl is None else repl
        muts.append((name, line[: m.start()] + r + line[m.end():]))
    if m := IF_RE.match(line):
        muts.append(("negate-condition", f"{m[1]}{m[2]} not ({m[3]}):{m[4] or ''}"))
    if m := RAISE_RE.match(line):
        muts.append(("drop-raise", f"{m[1]}pass"))
    if m := RETURN_RE.match(line):
        muts.append(("return-none", f"{m[1]}return None"))
    return muts


def string_lines(source: str) -> set[int]:
    """Lines that belong to string literals spanning lines (docstrings, help text).

    Mutating those produces equivalent mutants that no test should be expected to kill.
    """
    skip: set[int] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.end_lineno and node.end_lineno > node.lineno:
                skip.update(range(node.lineno, node.end_lineno + 1))
        if isinstance(node, ast.Expr) and isinstance(getattr(node, "value", None), ast.Constant):
            skip.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return skip


def generate(tree: Path, patch: str, max_mutants: int, source_prefix: str) -> list[Mutant]:
    candidates: list[Mutant] = []
    for file, lines in added_lines(patch).items():
        if not file.startswith(source_prefix) or not file.endswith(".py"):
            continue
        text = (tree / file).read_text(encoding="utf-8")
        original = text.split("\n")
        skip = string_lines(text)
        for no in lines:
            if no in skip:
                continue
            before = original[no - 1]
            for op, after in _line_mutations(before):
                content_lines = original.copy()
                content_lines[no - 1] = after
                content = "\n".join(content_lines)
                try:
                    compile(content, file, "exec")
                except SyntaxError:
                    continue
                candidates.append(Mutant(0, file, no, op, before.strip(), after.strip(), content))
    # Spread the budget across operators and lines deterministically.
    picked: list[Mutant] = []
    by_round: list[Mutant] = []
    buckets: dict[str, list[Mutant]] = {}
    for m in candidates:
        buckets.setdefault(m.operator, []).append(m)
    while len(by_round) < max_mutants and any(buckets.values()):
        for op in sorted(buckets):
            if buckets[op] and len(by_round) < max_mutants:
                # take from alternating ends so mutants cover the whole patch
                bucket = buckets[op]
                by_round.append(bucket.pop(0 if len(by_round) % 2 == 0 else -1))
    for i, m in enumerate(sorted(by_round, key=lambda m: (m.file, m.line, m.operator)), 1):
        m.id = i
        picked.append(m)
    return picked


def stage(mutants: list[Mutant], dest: Path, feature_tests: list[str]) -> None:
    for m in mutants:
        d = dest / f"{m.id:03d}"
        d.mkdir(parents=True, exist_ok=True)
        (d / "mutant.py").write_text(m.content, encoding="utf-8", newline="\n")
        (d / "meta.json").write_text(json.dumps({
            "id": m.id, "file": m.file, "line": m.line, "operator": m.operator,
            "before": m.before, "after": m.after, "feature_tests": feature_tests,
        }, indent=2), encoding="utf-8")
