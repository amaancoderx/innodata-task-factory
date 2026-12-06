"""Harbor validation matrix: every packaged task must score 0.0 with nop and 1.0 with oracle."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from .pipeline import ROOT, log

EXPECTED = {"nop": 0.0, "oracle": 1.0}


def harbor_bin() -> str:
    local = Path(sys.executable).parent / ("harbor.exe" if os.name == "nt" else "harbor")
    return str(local) if local.exists() else (shutil.which("harbor") or "harbor")


def _find_reward(out_dir: Path) -> float | None:
    # Harbor writes one result.json per trial; the verifier reward lives under verifier_result.
    for path in sorted(out_dir.rglob("result.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        vr = data.get("verifier_result") if isinstance(data, dict) else None
        if isinstance(vr, dict):
            rewards = vr.get("rewards") or {}
            if "reward" in rewards:
                return float(rewards["reward"])
    return None


def run_one(task_dir: Path, agent: str, out_root: Path) -> dict:
    out = out_root / agent
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    cmd = [harbor_bin(), "run", "-p", str(task_dir), "-a", agent, "-k", "1", "-o", str(out),
           "--no-delete", "-y"]
    t0 = time.time()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    (out / "harbor_stdout.log").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    reward = _find_reward(out)
    return {"agent": agent, "command": " ".join(["harbor", *cmd[1:]]), "exit_code": proc.returncode,
            "reward": reward, "expected": EXPECTED[agent],
            "ok": reward is not None and abs(reward - EXPECTED[agent]) < 1e-9,
            "seconds": round(time.time() - t0, 1)}


def container_ids() -> set[str]:
    return set(subprocess.run(["docker", "ps", "-aq", "--no-trunc"],
                              capture_output=True, text=True).stdout.split())


def cleanup_containers(before: set[str]) -> None:
    # --no-delete keeps trial containers for inspection. Once the result is recorded, remove only
    # the containers this Harbor run created, so a small machine keeps up and nothing else is touched.
    created = container_ids() - before
    if created:
        subprocess.run(["docker", "rm", "-f", *created], capture_output=True)


def run_all(cfg: dict, only: list[str] | None = None) -> bool:
    tasks_root = ROOT / cfg["factory"]["tasks_dir"]
    results = {}
    all_ok = True
    for task_dir in sorted(p for p in tasks_root.iterdir() if (p / "task.toml").exists()):
        if only and task_dir.name not in only:
            continue
        out_root = ROOT / "evidence" / task_dir.name / "harbor"
        results[task_dir.name] = []
        for agent in ("nop", "oracle"):
            log(f"harbor {agent}: {task_dir.name}")
            before = container_ids()
            r = run_one(task_dir, agent, out_root)
            results[task_dir.name].append(r)
            log(f"  reward={r['reward']} expected={r['expected']} ok={r['ok']} ({r['seconds']}s)")
            all_ok &= r["ok"]
            cleanup_containers(before)
        (out_root / "matrix.json").write_text(json.dumps(results[task_dir.name], indent=2), encoding="utf-8")
    summary_path = ROOT / "evidence" / "harbor_matrix.json"
    merged = json.loads(summary_path.read_text()) if summary_path.exists() else {}
    merged.update(results)
    summary_path.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return all_ok
