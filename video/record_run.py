"""Record a real factory run: every output line with the time it appeared (asciicast-like JSON)."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cmd = [sys.executable, "-u", "-m", "factory", "all", "--only", sys.argv[1]]
env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
t0 = time.time()
events = [[0.0, f"$ python -m factory all --only {sys.argv[1]}"]]
proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        text=True, encoding="utf-8", errors="replace", env=env)
for line in proc.stdout:
    events.append([round(time.time() - t0, 2), line.rstrip("\n")])
    print(line, end="", flush=True)
proc.wait()
events.append([round(time.time() - t0, 2), f"[exit code {proc.returncode}]"])
(ROOT / "video" / "run_recording.json").write_text(json.dumps(
    {"command": " ".join(cmd[2:]), "recorded_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"),
     "events": events}, indent=1), encoding="utf-8")
