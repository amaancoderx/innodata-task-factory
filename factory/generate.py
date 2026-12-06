"""Generator backends: produce generation records (generations/<id>/) for the factory.

The factory never trusts a generator. A record is only proposed text; `python -m factory build`
decides whether it becomes a task. Two backends exist:

  agent       A coding agent writes the record files directly in the same format.
              The five sample tasks in tasks/ were produced this way (see docs/TECHNICAL.md).
  openrouter  Any chat model behind an OpenAI-compatible endpoint (OPENROUTER_API_KEY).
              Two calls per task: propose (structured plan), then implement (record files).

Usage:
  python -m factory.generate propose --n 10          # writes generations/_proposals.json
  python -m factory.generate implement --id <id>     # writes generations/<id>/
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import ssl
import urllib.request
from pathlib import Path

from .pipeline import ROOT, load_config
from .records import AXES, parse_edits
from .variation import jaccard, tokens

ENDPOINT = os.environ.get("TF_LLM_ENDPOINT", "https://openrouter.ai/api/v1/chat/completions")
MODEL = os.environ.get("TF_LLM_MODEL", "anthropic/claude-sonnet-4.5")


def chat(system: str, user: str, max_tokens: int = 16000) -> str:
    key = os.environ["OPENROUTER_API_KEY"]
    body = json.dumps({"model": MODEL, "max_tokens": max_tokens, "temperature": 0.4,
                       "messages": [{"role": "system", "content": system},
                                    {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(ENDPOINT, body, {"Authorization": f"Bearer {key}",
                                                  "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600, context=ssl.create_default_context()) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def inventory(clone: Path, source_dir: str) -> str:
    """Public API surface of the repository: module -> public classes/functions with signatures."""
    lines = []
    for path in sorted((clone / source_dir).glob("*.py")):
        if path.name.startswith("_"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = []
        for node in tree.body:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and not node.name.startswith("_"):
                names.append(node.name)
        lines.append(f"{path.relative_to(clone).as_posix()}: {', '.join(names)}")
    return "\n".join(lines)


PROPOSE_SYSTEM = """You design feature-development tasks for evaluating AI coding agents.
Each task adds a realistic, self-contained feature (or deliberately changes an existing
behaviour) to the given repository. Never propose bug fixes, refactors, docs-only or
performance work. Every feature must be testable with the repository's own pytest suite,
must not need network access or credentials, and must not already exist."""

PROPOSE_USER = """Repository: {repo} at {commit}
Public API inventory:
{inventory}

Variation axes (each task must use a different axis):
{axes}

Return JSON only: a list of {n} objects with keys id (kebab-case, prefixed with the repo
name), title, axis, kind ("new-feature" or "behaviour-change"), summary (2-3 sentences),
novel_identifiers (new public names that must not exist yet), files (source files to change)."""

IMPLEMENT_SYSTEM = """You implement one feature task package. Output exactly four fenced blocks,
in this order, and nothing else:
```instruction.md      -> the complete requirement document for the solver. Specify every
                          public name, signature, message and rule the tests rely on.
```edits.txt           -> SEARCH/REPLACE blocks against the given source (format below).
                          Only files under src/. SEARCH text must match exactly once.
```test_feature.py     -> pytest tests (6-12) that fail before and pass after the change.
                          Use the `runner` fixture (click.testing.CliRunner). Test behaviour
                          and boundaries tightly enough that small mutations are caught.
```spec.toml           -> id, title, axis, kind, difficulty, generator, novel_identifiers, summary.
Edit block format:
<<<<<<< SEARCH path/to/file.py
<exact existing lines>
=======
<replacement lines>
>>>>>>> REPLACE"""


def _blocks(text: str) -> dict[str, str]:
    found = dict(re.findall(r"```(instruction\.md|edits\.txt|test_feature\.py|spec\.toml)\n(.*?)\n```", text, re.S))
    missing = {"instruction.md", "edits.txt", "test_feature.py", "spec.toml"} - set(found)
    if missing:
        raise ValueError(f"model output is missing blocks: {sorted(missing)}")
    parse_edits(found["edits.txt"])  # fail early on malformed edits
    return found


def propose(n: int) -> list[dict]:
    cfg = load_config()
    rc = cfg["repo"]
    clone = ROOT / cfg["factory"]["work_dir"] / rc["name"].split("/")[-1]
    raw = chat(PROPOSE_SYSTEM, PROPOSE_USER.format(
        repo=rc["name"], commit=rc["base_commit"], inventory=inventory(clone, rc["source_dir"]),
        axes="\n".join(f"- {k}: {v}" for k, v in AXES.items()), n=n * 2))
    candidates = json.loads(raw[raw.index("["): raw.rindex("]") + 1])
    # Greedy diversity selection: one per axis, lowest overlap with what is already chosen.
    chosen: list[dict] = []
    for c in sorted(candidates, key=lambda c: c["axis"]):
        if len(chosen) == n or c["axis"] not in AXES or any(c["axis"] == x["axis"] for x in chosen):
            continue
        if all(jaccard(tokens(c["summary"]), tokens(x["summary"])) <= cfg["factory"]["max_summary_jaccard"] for x in chosen):
            chosen.append(c)
    (ROOT / "generations" / "_proposals.json").write_text(json.dumps(chosen, indent=2), encoding="utf-8")
    return chosen


def implement(task_id: str, feedback: str = "") -> Path:
    cfg = load_config()
    rc = cfg["repo"]
    clone = ROOT / cfg["factory"]["work_dir"] / rc["name"].split("/")[-1]
    proposal = next(p for p in json.loads((ROOT / "generations" / "_proposals.json").read_text())
                    if p["id"] == task_id)
    sources = "\n\n".join(f"### {f}\n{(clone / f).read_text(encoding='utf-8')}" for f in proposal["files"])
    user = f"Task proposal:\n{json.dumps(proposal, indent=2)}\n\nSource files:\n{sources}"
    if feedback:
        user += f"\n\nThe previous attempt was rejected by the factory:\n{feedback}\nFix it."
    blocks = _blocks(chat(IMPLEMENT_SYSTEM, user))
    out = ROOT / "generations" / task_id
    out.mkdir(parents=True, exist_ok=True)
    for name, content in blocks.items():
        (out / name).write_text(content + "\n", encoding="utf-8", newline="\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["propose", "implement"])
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--id")
    ap.add_argument("--feedback", default="", help="rejection reasons from the last factory run")
    a = ap.parse_args()
    if a.command == "propose":
        print(json.dumps(propose(a.n), indent=2))
    else:
        print(implement(a.id, a.feedback))


if __name__ == "__main__":
    main()
