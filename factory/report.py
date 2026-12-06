"""Write evidence/REPORT.md: one table that shows every task passed every gate."""

from __future__ import annotations

import json

from .pipeline import ROOT


def write(cfg: dict) -> None:
    ev = ROOT / "evidence"
    # Source of truth: each task's own factory_result.json, in generation order.
    ids = sorted(p.name for p in (ROOT / cfg["factory"]["generations_dir"]).iterdir()
                 if (p / "spec.toml").exists())
    summary = [json.loads((ev / i / "factory_result.json").read_text())
               for i in ids if (ev / i / "factory_result.json").exists()]
    (ev / "factory_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    matrix = json.loads((ev / "harbor_matrix.json").read_text()) if (ev / "harbor_matrix.json").exists() else {}
    variation = json.loads((ev / "variation.json").read_text()) if (ev / "variation.json").exists() else {}
    rc = cfg["repo"]
    lines = [
        "# Validation report",
        "",
        f"Repository `{rc['name']}` at `{rc['base_commit']}` ({rc['base_ref']}).",
        "",
        "| task | axis | factory gate | fail_to_pass | pass_to_pass | mutation score | harbor nop | harbor oracle |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in summary:
        h = {x["agent"]: x for x in matrix.get(r["id"], [])}
        def cell(agent: str) -> str:
            x = h.get(agent)
            if not x:
                return "not run"
            return f"{x['reward']} {'PASS' if x['ok'] else 'FAIL'} (expected {x['expected']})"
        axis = variation.get("axes", {}).get(r["id"], "")
        lines.append(
            f"| `{r['id']}` | {axis} | {r['status']} | {r['fail_to_pass']} | {r['pass_to_pass']} | "
            f"{r['mutants_killed']}/{r['mutants_total']} ({r['mutation_score']}) | {cell('nop')} | {cell('oracle')} |")
    lines += ["", "## Variation guard", "",
              f"Max summary similarity between any two tasks: {variation.get('max_pair_jaccard')} "
              f"(limit {cfg['factory']['max_summary_jaccard']}). Violations: "
              f"{variation.get('violations') or 'none'}.", ""]
    for r in summary:
        if r["existing_broken_by_oracle"]:
            lines += [f"`{r['id']}` is a behaviour change. Existing tests whose expectation it changes "
                      f"(excluded from pass_to_pass, listed for review): "
                      + ", ".join(f"`{t}`" for t in r["existing_broken_by_oracle"]), ""]
        if r["reasons"]:
            lines += [f"`{r['id']}` rejected: " + "; ".join(r["reasons"]), ""]
    (ev / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Keep the README results table in step with the evidence.
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    start, end = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
    if start in text and end in text:
        table = "\n".join(lines[4:4 + 2 + len(summary)])
        text = text[: text.index(start) + len(start)] + "\n" + table + "\n" + text[text.index(end):]
        readme.write_text(text, encoding="utf-8")
    print("\n".join(lines))
