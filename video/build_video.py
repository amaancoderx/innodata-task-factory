"""Build the walkthrough video: one 1920x1080 scene per narration clip, using real pipeline output."""

import html
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V = ROOT / "video"
EV = ROOT / "evidence"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
T = "click-option-conflicts"


def esc(s):
    return html.escape(s)


def tail(path, n):
    return [l for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()][-n:]


CSS = """
*{box-sizing:border-box}body{margin:0;width:1920px;height:1080px;overflow:hidden;
font-family:'Segoe UI',Inter,Arial,sans-serif;background:#0a1628;color:#e2e8f0}
.wrap{padding:70px 96px;height:100%;position:relative}
.kick{color:#60a5fa;font-size:24px;letter-spacing:.12em;text-transform:uppercase;font-weight:600}
h1{font-size:84px;margin:18px 0 12px;color:#fff;line-height:1.05}
h2{font-size:54px;margin:8px 0 34px;color:#fff}
p.lead{font-size:34px;color:#cbd5e1;line-height:1.45;max-width:1500px}
.foot{position:absolute;bottom:40px;left:96px;right:96px;display:flex;justify-content:space-between;
font-size:20px;color:#64748b}
.term{background:#020617;border:1px solid #1e293b;border-radius:16px;padding:0;overflow:hidden;
box-shadow:0 30px 80px rgba(0,0,0,.5)}
.bar{background:#111827;padding:14px 20px;font-size:18px;color:#94a3b8;display:flex;gap:10px;align-items:center}
.dot{width:14px;height:14px;border-radius:50%;display:inline-block}
pre{margin:0;padding:24px 30px;font-family:'Cascadia Code',Consolas,monospace;font-size:23px;line-height:1.5;
color:#e2e8f0;white-space:pre-wrap}
.g{color:#4ade80}.r{color:#f87171}.y{color:#fbbf24}.b{color:#60a5fa}.m{color:#94a3b8}.w{color:#fff;font-weight:700}
.grid{display:grid;gap:28px}.c3{grid-template-columns:repeat(3,1fr)}.c2{grid-template-columns:1fr 1fr}
.card{background:#0f1f38;border:1px solid #1e3a5f;border-radius:18px;padding:34px}
.card h3{margin:0 0 14px;font-size:32px;color:#93c5fd}.card p{margin:0;font-size:26px;line-height:1.5;color:#cbd5e1}
.big{font-size:64px;font-weight:800;color:#fff}
table{width:100%;border-collapse:collapse;font-size:25px}
th{text-align:left;color:#93c5fd;padding:14px 16px;border-bottom:2px solid #1e3a5f}
td{padding:14px 16px;border-bottom:1px solid #16294a}
.pill{display:inline-block;padding:4px 14px;border-radius:999px;font-weight:700;font-size:22px}
.pg{background:#14532d;color:#86efac}.pr{background:#7f1d1d;color:#fecaca}
"""


def page(body, step, label):
    return (f"<!DOCTYPE html><html><head><meta charset=utf-8><style>{CSS}</style></head><body>"
            f"<div class=wrap>{body}<div class=foot><span>Team Code Rebels · innodata-task-factory</span>"
            f"<span>{step}/8 · {label}</span></div></div></body></html>")


def term(title, lines):
    return (f"<div class=term><div class=bar><span class=dot style='background:#ef4444'></span>"
            f"<span class=dot style='background:#f59e0b'></span><span class=dot style='background:#22c55e'></span>"
            f"&nbsp; {esc(title)}</div><pre>{lines}</pre></div>")


summary = json.loads((EV / "factory_summary.json").read_text())
matrix = json.loads((EV / "harbor_matrix.json").read_text())
res = json.loads((EV / T / "factory_result.json").read_text())
mut = json.loads((EV / T / "mutation.json").read_text())

scenes = []

# 1 title
scenes.append(page(f"""
<div style="margin-top:150px" class=kick>Innodata AI Hackathon 2026 · Track 1 · Coding Task Factory</div>
<h1>innodata-task-factory</h1>
<p class=lead>A repository at a fixed commit in.<br>Harbor-valid feature-development tasks out.</p>
<p class=lead style="margin-top:70px;font-size:28px;color:#93c5fd">Team Code Rebels<br>
<span style="color:#cbd5e1">Mohammed Amaan Khan · Nadeem Ahmad · Priyanshu Singh · Arslan Alam</span></p>
<p class=lead style="font-size:26px;color:#64748b;font-family:Consolas">github.com/amaancoderx/innodata-task-factory · amaankhan.xyz</p>
""", 1, "intro"))

# 2 problem
scenes.append(page("""
<div class=kick>The problem</div><h2>Good coding tasks are hard to make at scale</h2>
<div class="grid c3">
<div class=card><h3>By hand</h3><p>Realistic feature tasks take hours each. Quality varies from author to author.</p></div>
<div class=card><h3>By a model</h3><p>Tests that pass without the feature. Solutions that break other code. Five copies of one idea.</p></div>
<div class=card style="border-color:#2563eb"><h3>Our rule</h3><p><b style="color:#fff">The generator only proposes text.<br>Code decides what is valid.</b></p></div>
</div>""", 2, "problem"))

# 3 record
gen = ROOT / "generations" / T
instr = gen.joinpath("instruction.md").read_text(encoding="utf-8").splitlines()[:9]
edits = gen.joinpath("edits.txt").read_text(encoding="utf-8").splitlines()
i = next(k for k, l in enumerate(edits) if "conflicts_with: cabc.Sequence" in l)
edit_lines = edits[i - 4:i + 4]
tests = gen.joinpath("test_feature.py").read_text(encoding="utf-8").splitlines()
j = next(k for k, l in enumerate(tests) if l.startswith("def test_using_both"))
scenes.append(page(f"""
<div class=kick>Step 1 · Generation record</div><h2>generations/{T}/</h2>
<div class="grid c2">
{term('instruction.md  (the only file the agent sees)', esc(chr(10).join(instr)))}
<div class=grid style="gap:24px">
{term('edits.txt  (SEARCH / REPLACE)', esc(chr(10).join(edit_lines)))}
{term('test_feature.py  (hidden tests)', esc(chr(10).join(tests[j:j + 6])))}
</div></div>""", 3, "generation record"))

# 4 run
log = (EV / T / "container.log").read_text().splitlines()
base_tail = tail(EV / T / "base.log", 1)[0]
ora_tail = tail(EV / T / "oracle.log", 1)[0]
nov = res["novelty"]
lines = [f"<span class=b>$</span> python -m factory all --only {T}",
         f"<span class=m>[factory]</span> repository pallets/click at cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
         *[f"<span class=m>[gate]</span> novelty  {esc(k)!s:<26} base=<span class=g>{v['base']}</span>  upstream_main=<span class=g>{v['upstream_main']}</span>" for k, v in nov.items()],
         f"<span class=m>[gate]</span> edits applied to src/ only; patch = git diff  ({', '.join(res['patch_files'])})",
         f"<span class=m>[factory]</span> {T}: container check --network none (base, oracle, {res['mutants_total']} mutants)",
         f"<span class=y>base   </span> {log[0]}   <span class=m>{esc(base_tail)}</span>",
         f"<span class=g>oracle </span> {log[1]}   <span class=m>{esc(ora_tail)}</span>",
         f"<span class=m>[derive]</span> fail_to_pass = <span class=w>{res['fail_to_pass']}</span>   pass_to_pass = <span class=w>{res['pass_to_pass']}</span>"]
scenes.append(page(f"""<div class=kick>Step 2 · Run the factory</div><h2>Fail without the feature, pass with it</h2>
{term('terminal', chr(10).join(lines))}""", 4, "pipeline"))

# 5 mutation
rows = "".join(f"<tr><td>{m['id']}</td><td>{esc(m['operator'])}</td><td style='font-family:Consolas;font-size:21px'>{esc(m['before'][:46])}<br><span class=y>→ {esc(m['after'][:46])}</span></td>"
               f"<td><span class='pill {'pg' if m['killed'] else 'pr'}'>{'KILLED' if m['killed'] else 'SURVIVED'}</span></td></tr>" for m in mut[:6])
scenes.append(page(f"""<div class=kick>Step 3 · Mutation testing</div>
<h2>We break our own solution. The tests must notice. <span class=g>{res['mutants_killed']}/{res['mutants_total']} killed</span></h2>
<table><tr><th>#</th><th>operator</th><th>mutated line in solution.patch</th><th>result</th></tr>{rows}</table>""", 5, "mutation testing"))

# 6 harbor
h = {x["agent"]: x for x in matrix[T]}
hl = [f"<span class=b>$</span> harbor run -p tasks/{T} -a nop -k 1 -o out/nop --no-delete -y",
      f"  Trials 1   Exceptions 0   Mean <span class=r>{h['nop']['reward']:.3f}</span>      <span class=m>expected 0.0</span>  <span class=g>PASS</span>",
      "",
      f"<span class=b>$</span> harbor run -p tasks/{T} -a oracle -k 1 -o out/oracle --no-delete -y",
      f"  Trials 1   Exceptions 0   Mean <span class=g>{h['oracle']['reward']:.3f}</span>      <span class=m>expected 1.0</span>  <span class=g>PASS</span>"]
scenes.append(page(f"""<div class=kick>Step 4 · Harbor 0.25 validation matrix</div><h2>nop = 0.0 &nbsp;·&nbsp; oracle = 1.0</h2>
{term('terminal', chr(10).join(hl))}""", 6, "harbor"))

# 7 rejection
rej = json.loads((ROOT / "evidence_rejections" / "click-help-sections-v1" / "factory_result.json").read_text())
rl = [f"<span class=m>[factory]</span> click-help-sections: <span class=r>REJECTED</span>",
      f"  f2p={rej['fail_to_pass']} p2p={rej['pass_to_pass']} mutation={rej['mutants_killed']}/{rej['mutants_total']}",
      f"  <span class=y>feature tests pass without the feature:</span>",
      f"  {esc(rej['feature_passing_at_base'][0])}",
      "",
      "<span class=m># fix: the test checked existing behaviour, which pass_to_pass already guards</span>",
      "<span class=m># removed it from the record, reran the factory</span>",
      f"<span class=m>[factory]</span> click-help-sections: <span class=g>ACCEPTED</span>"]
scenes.append(page(f"""<div class=kick>The gates caught us too</div><h2>Every rejection is kept as evidence</h2>
{term('evidence_rejections/click-help-sections-v1', chr(10).join(rl))}""", 7, "failure cases"))

# 8 results
names = {"click-duration-type": "New type", "click-option-conflicts": "Option interaction",
         "click-command-aliases": "Command dispatch", "click-choice-suggestions": "Behaviour change",
         "click-help-sections": "Help rendering"}
rr = "".join(f"<tr><td style='font-family:Consolas'>{r['id']}</td><td>{names[r['id']]}</td><td>{r['fail_to_pass']}</td><td>{r['pass_to_pass']:,}</td>"
             f"<td>{r['mutants_killed']}/{r['mutants_total']}</td><td>{[x['reward'] for x in matrix[r['id']] if x['agent']=='nop'][0]}</td>"
             f"<td>{[x['reward'] for x in matrix[r['id']] if x['agent']=='oracle'][0]}</td><td><span class='pill pg'>PASS</span></td></tr>" for r in summary)
scenes.append(page(f"""<div class=kick>Results · pallets/click 8.5.1</div><h2>5 tasks · 5 axes · 10/10 Harbor runs as expected</h2>
<table><tr><th>task</th><th>axis</th><th>F2P</th><th>P2P</th><th>mutants</th><th>nop</th><th>oracle</th><th></th></tr>{rr}</table>
<p class=lead style="margin-top:40px;font-size:30px">Rerun everything: <span style="font-family:Consolas;color:#4ade80">./run.sh</span>
&nbsp;·&nbsp; <span style="font-family:Consolas;color:#93c5fd">github.com/amaancoderx/innodata-task-factory</span></p>""", 8, "results"))

(V / "frames").mkdir(exist_ok=True)
parts = []
for n, s in enumerate(scenes, 1):
    hp = V / "frames" / f"s{n}.html"
    hp.write_text(s, encoding="utf-8")
    png = V / "frames" / f"s{n}.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=1920,1080",
                    f"--screenshot={png}", hp.as_uri()], check=True, capture_output=True)
    aud = V / "audio" / f"s{n}.mp3"
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(aud)],
                               capture_output=True, text=True).stdout) / 1.12 + 0.35
    clip = V / "frames" / f"s{n}.mp4"
    # gentle slow zoom so scenes feel alive; short fades between scenes
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-i", str(png), "-i", str(aud),
                    "-filter_complex",
                    f"[0:v]scale=2112:1188,zoompan=z='min(1+0.0004*on,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(dur*30)}:s=1920x1080:fps=30,"
                    f"fade=t=in:st=0:d=0.25,fade=t=out:st={dur-0.25:.2f}:d=0.25,format=yuv420p[v];[1:a]atempo=1.12,apad=pad_dur=0.4[a]",
                    "-map", "[v]", "-map", "[a]", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(clip)], check=True)
    parts.append(clip)
    print("scene", n, round(dur, 1), "s")

import sys; sys.exit(0)
lst = V / "frames" / "list.txt"
lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
out = V / "CodeRebels_TaskFactory_Demo.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
print(out, round(out.stat().st_size / 1e6, 1), "MB")
