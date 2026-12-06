"""Run each mutant of the reference solution against the hidden feature tests.

A mutant is "killed" when at least one feature test fails on it. Runs inside the task container.
"""

import json
import subprocess
import sys
from pathlib import Path

mut_dir, out = Path(sys.argv[1]), Path(sys.argv[2])
results = []
for meta_path in sorted(mut_dir.glob("*/meta.json")):
    meta = json.loads(meta_path.read_text())
    target = Path("/app") / meta["file"]
    original = target.read_text()
    target.write_text((meta_path.parent / "mutant.py").read_text())
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
             *meta["feature_tests"]],
            cwd="/app", capture_output=True, text=True, timeout=300,
        )
        killed = proc.returncode != 0
        tail = proc.stdout.strip().splitlines()[-1:] if proc.stdout else []
    except subprocess.TimeoutExpired:
        killed, tail = True, ["timeout"]
    finally:
        target.write_text(original)
    results.append({**{k: meta[k] for k in ("id", "operator", "file", "line", "before", "after")},
                    "killed": killed, "pytest": tail})
    print(f"mutant {meta['id']:>3} {meta['operator']:<18} {'KILLED' if killed else 'SURVIVED'}")

out.write_text(json.dumps(results, indent=2))
