"""Render video/run_recording.json (a real, timestamped run) as a terminal video clip.

Output lines appear at their recorded times. Long waits (tests running) are compressed and a
"sped up" badge plus the real elapsed clock are shown, so viewers always know the true timing.
"""

import json
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

V = Path(__file__).resolve().parent
rec = json.loads((V / "run_recording.json").read_text(encoding="utf-8"))
events = rec["events"]
FPS, W, H = 20, 1920, 1080
mono = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 25)
monob = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 25)
ui = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30)
uis = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 24)
INTRO = 10.5  # seconds of narration at the start, played over the first lines

# Map real time -> video time. Gaps over 2 s become short, sped-up stretches.
INTRO = 10.2 / 1.12
raw, vt, prev = [], 0.4, 0.0
for t, line in events:
    gap = t - prev
    vt += min(gap, 0.12) if gap <= 2 else 1.0
    raw.append((vt, t, line, gap > 2, gap))
    prev = t
scale = (INTRO - 0.4) / raw[-1][0]
timeline = [(v * scale, t, l, sp, g) for v, t, l, sp, g in raw]
total = timeline[-1][0] + 2.0


def colour(line):
    if "ACCEPTED" in line or "ok=True" in line or "PASS" in line:
        return (74, 222, 128)
    if "REJECTED" in line or "Traceback" in line or "ok=False" in line:
        return (248, 113, 113)
    if line.startswith("$"):
        return (96, 165, 250)
    if line.startswith("|") or line.startswith("#"):
        return (203, 213, 225)
    return (226, 232, 240)


def wrap(line):
    return textwrap.wrap(line, 112) or [""]


proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(V / "audio" / "live.mp3"),
                         "-filter_complex", "[1:a]atempo=1.12,apad[a]", "-map", "0:v", "-map", "[a]", "-t", f"{total:.2f}",
                         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                         "-c:a", "aac", "-b:a", "160k", "-ar", "44100", str(V / "frames" / "live.mp4")],
                        stdin=subprocess.PIPE)

n_frames = int(total * FPS)
for f in range(n_frames):
    now = f / FPS
    shown = [e for e in timeline if e[0] <= now]
    nxt = next((e for e in timeline if e[0] > now), None)
    # real clock: interpolate between recorded times while a gap is being compressed
    if nxt and shown:
        a, b = shown[-1], nxt
        frac = (now - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0
        real = a[1] + frac * (b[1] - a[1])
        speeding = b[3]
        factor = int(b[4] / max(b[0] - a[0], 0.01)) if speeding else 1
    else:
        real = shown[-1][1] if shown else 0
        speeding, factor = False, 1

    img = Image.new("RGB", (W, H), (10, 22, 40))
    d = ImageDraw.Draw(img)
    d.text((96, 50), "LIVE RUN · UNEDITED TERMINAL OUTPUT", font=ui, fill=(96, 165, 250))
    d.text((96, 92), f"recorded {rec['recorded_at']} · pallets/click 8.5.1 · Harbor 0.25.0",
           font=uis, fill=(148, 163, 184))
    # terminal window
    d.rounded_rectangle((80, 150, W - 80, H - 90), 18, fill=(2, 6, 23), outline=(30, 41, 59), width=2)
    d.rounded_rectangle((80, 150, W - 80, 200), 18, fill=(17, 24, 39))
    d.rectangle((80, 182, W - 80, 200), fill=(17, 24, 39))
    for i, c in enumerate([(239, 68, 68), (245, 158, 11), (34, 197, 94)]):
        d.ellipse((104 + i * 26, 168, 118 + i * 26, 182), fill=c)
    d.text((200, 162), "innodata-task-factory  —  bash".replace("—", "·"), font=uis, fill=(148, 163, 184))
    rows = []
    for e in shown:
        for part in wrap(e[2]):
            rows.append((part, colour(e[2])))
    rows = rows[-23:]
    y = 220
    for text, c in rows:
        d.text((112, y), text, font=monob if c != (226, 232, 240) else mono, fill=c)
        y += 33
    if nxt and int(now * 2) % 2 == 0:
        d.rectangle((112, y + 4, 126, y + 28), fill=(226, 232, 240))
    # status badges
    m, s = divmod(int(real), 60)
    d.rounded_rectangle((W - 420, 50, W - 96, 110), 14, fill=(15, 31, 56))
    d.text((W - 400, 62), f"real time {m:02d}:{s:02d}", font=ui, fill=(226, 232, 240))
    if speeding:
        d.rounded_rectangle((W - 760, 50, W - 440, 110), 14, fill=(120, 53, 15))
        d.text((W - 742, 62), f"▶▶ sped up {max(factor, 2)}x", font=ui, fill=(253, 230, 138))
    d.text((96, H - 70), "Team Code Rebels · innodata-task-factory", font=uis, fill=(100, 116, 139))
    proc.stdin.write(img.tobytes())

proc.stdin.close()
proc.wait()
print("live clip", round(total, 1), "s")
