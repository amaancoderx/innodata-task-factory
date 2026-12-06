"""Build the submission deck (deck/deck.html -> deck/CodeRebels_TaskFactory.pdf) from evidence/.

All numbers on the slides are read from the evidence files, so the deck cannot drift from the
results. Run after `python -m factory all`.
"""

import html
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"
OUT = ROOT / "deck"

summary = json.loads((EV / "factory_summary.json").read_text())
matrix = json.loads((EV / "harbor_matrix.json").read_text()) if (EV / "harbor_matrix.json").exists() else {}
variation = json.loads((EV / "variation.json").read_text())
REPO_URL = "https://github.com/amaancoderx/innodata-task-factory"

accepted = [r for r in summary if r["status"] == "accepted"]
f2p_total = sum(r["fail_to_pass"] for r in accepted)
killed = sum(r["mutants_killed"] for r in accepted)
mutants = sum(r["mutants_total"] for r in accepted)
p2p = max((r["pass_to_pass"] for r in accepted), default=0)
harbor_ok = sum(1 for t in matrix.values() for x in t if x["ok"])
harbor_runs = sum(len(t) for t in matrix.values())

TITLES = {
    "click-duration-type": ("New type", "Duration: <code>90s</code>, <code>1h30m</code>, <code>2d</code> to timedelta, with inclusive bounds"),
    "click-option-conflicts": ("Option interaction", "<code>conflicts_with=</code>: symmetric, only for explicit values, before the callback"),
    "click-command-aliases": ("Command dispatch", "<code>aliases=</code>: group resolves <code>ls</code> to <code>list</code>, canonical name, help, collisions"),
    "click-choice-suggestions": ("Behaviour change", "Choice errors say <em>Did you mean 'green'?</em>, case-aware, switchable"),
    "click-help-sections": ("Help rendering", "<code>help_group=</code>: options under named sections in <code>--help</code>"),
}


def rows() -> str:
    out = []
    for r in summary:
        h = {x["agent"]: x for x in matrix.get(r["id"], [])}
        nop = h.get("nop", {}).get("reward", "n/a")
        ora = h.get("oracle", {}).get("reward", "n/a")
        ok = all(x["ok"] for x in h.values()) and len(h) == 2
        axis, desc = TITLES.get(r["id"], (variation["axes"].get(r["id"], ""), ""))
        out.append(
            f"<tr><td><b>{html.escape(r['id'])}</b><br><span class=dim>{desc}</span></td><td>{axis}</td>"
            f"<td class=num>{r['fail_to_pass']}</td><td class=num>{r['pass_to_pass']}</td>"
            f"<td class=num>{r['mutants_killed']}/{r['mutants_total']}</td>"
            f"<td class=num>{nop}</td><td class=num>{ora}</td>"
            f"<td class='num {'ok' if ok else 'bad'}'>{'PASS' if ok else 'CHECK'}</td></tr>")
    return "\n".join(out)


SLIDES = f"""
<section class="title">
  <div class=kicker>Innodata AI Hackathon 2026 · Track 1 · Coding Task Factory</div>
  <h1>innodata-task-factory</h1>
  <p class=lead>A repository at a fixed commit in, Harbor-valid feature tasks out.<br>
  The generator only proposes text. Deterministic code decides what is valid.</p>
  <div class=team><b>Team Code Rebels</b><br>Mohammed Amaan Khan (Leader) · Nadeem Ahmad · Priyanshu Singh · Arslan Alam</div>
  <div class=link>{REPO_URL}</div>
</section>

<section>
  <h2>The problem</h2>
  <div class=cols>
    <div><h3>Hand-made tasks do not scale</h3><p>Benchmarks for AI coding agents need many realistic
    feature tasks. Writing each one by hand is slow, and quality varies.</p></div>
    <div><h3>Generated tasks are easy to get wrong</h3><p>A model can write a task whose tests pass
    without the feature, a reference solution that breaks other code, or five copies of the same
    idea with different names.</p></div>
    <div><h3>So validity must be proven</h3><p>Every task must start from a real green commit, fail
    without the feature, pass with it, keep every existing test green and score 0.0 / 1.0 in Harbor.</p></div>
  </div>
</section>

<section>
  <h2>Our approach: generator proposes, code decides</h2>
  <div class=flow>
    <div class=box><b>Generation record</b><br>instruction.md<br>edits.txt (SEARCH/REPLACE)<br>test_feature.py<br>spec.toml (axis, kind, new names)</div>
    <div class=arrow>→</div>
    <div class=box><b>Gates</b><br>variation guard<br>novelty vs base and upstream main<br>spec coverage<br>edits apply, src/ only</div>
    <div class=arrow>→</div>
    <div class=box><b>One offline container</b><br>base run: tests must fail<br>oracle run: all must pass<br>mutants: tests must kill them</div>
    <div class=arrow>→</div>
    <div class=box><b>Harbor package</b><br>F2P / P2P derived from runs<br>harbor nop = 0.0<br>harbor oracle = 1.0</div>
  </div>
  <p class=note>The solution patch is made by <code>git diff</code>, never written by a model. The test lists are measured, never declared.</p>
</section>

<section>
  <h2>Results</h2>
  <div class=kpis>
    <div><span>{len(accepted)}/{len(summary)}</span>tasks accepted</div>
    <div><span>{harbor_ok}/{harbor_runs}</span>Harbor runs as expected</div>
    <div><span>{f2p_total}</span>hidden feature tests</div>
    <div><span>{p2p:,}</span>existing tests guarded per task</div>
    <div><span>{killed}/{mutants}</span>mutants killed</div>
  </div>
  <table>
    <tr><th>task</th><th>axis</th><th>F2P</th><th>P2P</th><th>mutants killed</th><th>nop</th><th>oracle</th><th></th></tr>
    {rows()}
  </table>
  <p class=note>pallets/click 8.5.1 · base commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 · Harbor 0.25.0</p>
</section>

<section>
  <h2>Variation that is enforced, not hoped for</h2>
  <div class=cols>
    <div><h3>One axis per task</h3><p>new type · option interaction · command dispatch ·
    behaviour change · help rendering. The guard rejects a batch where two tasks share an axis
    or a new identifier.</p></div>
    <div><h3>Measured overlap</h3><p>Largest summary similarity between any two tasks:
    <b>{variation['max_pair_jaccard']}</b> (limit 0.35). Violations: <b>{len(variation['violations'])}</b>.</p></div>
    <div><h3>Different code paths</h3><p>types.py conversion · Command.parse_args ·
    Group.get_command / resolve_command · Choice error messages · Command.format_options.</p></div>
  </div>
</section>

<section>
  <h2>Why the tests can be trusted</h2>
  <div class=cols>
    <div><h3>Discriminating</h3><p>No hidden test may pass on the base commit. Partial solutions
    still get partial credit (collection errors do not stop the suite).</p></div>
    <div><h3>Mutation-tested</h3><p>Mutants on every line the reference adds: boundaries, and/or,
    constants, negated conditions, dropped raise, return None. The gate needs ≥ 80% killed.</p></div>
    <div><h3>Tamper-resistant</h3><p>The verifier restores the original tests from the base commit,
    adds hidden tests only at grading time and always rewrites reward.txt.</p></div>
  </div>
  <p class=note>The gates caught real problems during the build. They are kept as evidence:
  a docstring-only mutant set gave 0.75 and was rejected, then the mutation step was fixed to skip string literals.</p>
</section>

<section>
  <h2>Implementation and repeatability</h2>
  <div class=cols>
    <div><h3>One command</h3><p><code>./run.sh</code>: install Harbor, build every task through the gates,
    run the nop/oracle matrix, write <code>evidence/REPORT.md</code>.</p></div>
    <div><h3>Hermetic starting point</h3><p>The task Dockerfile fetches the exact commit, asserts HEAD,
    and runs the existing suite during the build. If the start is not green, there is no image.</p></div>
    <div><h3>Model-agnostic</h3><p>Records come from a coding agent (used for these samples: Claude Code,
    Claude Opus 5.5) or the OpenRouter backend. Both go through the same gates.</p></div>
  </div>
  <p class=note>Stack: Python 3.12 · Harbor 0.25 · Docker · Git · pytest 8.4 · Claude Code</p>
</section>

<section>
  <h2>What comes next</h2>
  <div class=cols>
    <div><h3>Closed loop</h3><p>Feed the factory's rejection reasons back to the model automatically
    until a record passes or is dropped.</p></div>
    <div><h3>More repositories</h3><p>Same contract for zod (vitest) and jsoncpp (ctest): only the
    Dockerfile template and test-ID parser change.</p></div>
    <div><h3>Difficulty calibration</h3><p>Run reference agents on each task and keep the ones that
    separate strong from weak agents.</p></div>
  </div>
  <div class=link>{REPO_URL}</div>
</section>
"""

CSS = """
@page { size: 1280px 720px; margin: 0 }
* { box-sizing: border-box }
body { margin: 0; font-family: 'Segoe UI', Inter, Arial, sans-serif; color: #0f172a }
section { width: 1280px; height: 720px; padding: 56px 72px; page-break-after: always; position: relative;
  background: linear-gradient(180deg, #ffffff 0%, #f5f7fb 100%); overflow: hidden }
section::after { content: 'Code Rebels · innodata-task-factory'; position: absolute; bottom: 22px; right: 72px;
  font-size: 13px; color: #94a3b8 }
section.title { background: linear-gradient(135deg, #0b1f3a 0%, #12365f 60%, #1d4f8a 100%); color: #fff }
section.title::after { color: #9fb6d6 }
.kicker { font-size: 18px; letter-spacing: .08em; text-transform: uppercase; color: #93c5fd; margin-top: 70px }
h1 { font-size: 72px; margin: 18px 0 10px }
.lead { font-size: 26px; line-height: 1.45; color: #dbeafe; max-width: 1000px }
.team { margin-top: 60px; font-size: 20px; line-height: 1.6; color: #e2e8f0 }
.link { margin-top: 18px; font-size: 18px; color: #60a5fa; font-family: Consolas, monospace }
h2 { font-size: 40px; margin: 0 0 28px; color: #0b1f3a }
h3 { font-size: 21px; margin: 0 0 10px; color: #1d4f8a }
p { font-size: 18px; line-height: 1.5; margin: 0 }
.cols { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px }
.cols > div { background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; padding: 24px; min-height: 260px }
.flow { display: flex; align-items: stretch; gap: 10px }
.box { flex: 1; background: #fff; border: 1px solid #cbd5e1; border-radius: 14px; padding: 20px; font-size: 17px; line-height: 1.6 }
.box b { color: #1d4f8a; font-size: 19px }
.arrow { align-self: center; font-size: 34px; color: #64748b }
.note { margin-top: 26px; font-size: 16px; color: #475569 }
code { font-family: Consolas, monospace; font-size: .9em; background: #eef2f7; padding: 1px 5px; border-radius: 4px }
.kpis { display: flex; gap: 14px; margin-bottom: 18px }
.kpis div { flex: 1; background: #0b1f3a; color: #cbd5e1; border-radius: 12px; padding: 12px 16px; font-size: 14px }
.kpis span { display: block; font-size: 30px; font-weight: 700; color: #fff }
table { width: 100%; border-collapse: collapse; font-size: 14px; background: #fff }
th { text-align: left; background: #e8eef7; padding: 7px 9px; color: #0b1f3a }
td { padding: 7px 9px; border-top: 1px solid #e2e8f0; vertical-align: top }
.num { text-align: center; white-space: nowrap }
.dim { color: #64748b; font-size: 12.5px }
.ok { color: #15803d; font-weight: 700 } .bad { color: #b91c1c; font-weight: 700 }
"""

page = f"<!DOCTYPE html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>{SLIDES}</body></html>"
(OUT / "deck.html").write_text(page, encoding="utf-8")

chrome = next((p for p in [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    shutil.which("google-chrome") or "", shutil.which("chromium") or ""] if p and Path(p).exists()), None)
if chrome:
    pdf = OUT / "CodeRebels_TaskFactory.pdf"
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", (OUT / "deck.html").as_uri()], check=True,
                   capture_output=True)
    print(pdf, pdf.stat().st_size // 1024, "KB")
