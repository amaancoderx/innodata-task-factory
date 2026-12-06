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


from slides_template import slides
SLIDES = slides(globals())

CSS = """
a{color:#2563eb;text-decoration:underline}section.title a{color:#93c5fd}
.meta{margin-top:40px;width:1080px;background:transparent;font-size:21px}.meta td{border:none;color:#e2e8f0;padding:8px 0;vertical-align:top}.meta td:first-child{color:#93c5fd;width:220px;font-weight:600}
p.big{font-size:22px;margin-bottom:26px;line-height:1.5}
.cols2{display:grid;grid-template-columns:1.1fr 1fr;gap:28px}
pre.term{background:#0b1220;color:#e2e8f0;border-radius:14px;padding:24px;font-size:16px;line-height:1.6;margin:0;font-family:Consolas,monospace}
.pb{color:#60a5fa}.pm{color:#94a3b8}.pg{color:#4ade80}
.feat{display:grid;grid-template-columns:1fr 1fr;gap:12px 28px}.feat div{background:#fff;border:1px solid #e2e8f0;border-left:5px solid #1d4f8a;border-radius:10px;padding:12px 16px}.feat b{display:block;font-size:19px;color:#0b1f3a}.feat span{font-size:15.5px;color:#475569}
.arch{display:flex;gap:10px;align-items:stretch}.lane{flex:1;background:#fff;border:1px solid #cbd5e1;border-radius:14px;padding:18px;display:flex;flex-direction:column;gap:8px}.lane b{color:#1d4f8a;font-size:19px}.lane span{font-size:15px;background:#eef2f7;border-radius:6px;padding:6px 9px;font-family:Consolas,monospace}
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
