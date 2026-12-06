"""Grade a pytest JUnit report against SWE-bench-style test lists.

reward = 0.0 if any pass_to_pass test did not pass (failed, errored, skipped or missing)
reward = passed fail_to_pass / total fail_to_pass otherwise
"""

import argparse
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def test_id(case: ET.Element) -> str:
    # classname "tests.test_options" + name "test_x[a]" -> "tests/test_options.py::test_x[a]"
    cls = case.get("classname", "")
    parts = cls.split(".")
    # pytest puts the class (if any) after the module: tests.test_mod.TestClass
    mod_parts, cls_parts = [], []
    for p in parts:
        (cls_parts if (cls_parts or (p[:1].isupper())) else mod_parts).append(p)
    path = "/".join(mod_parts) + ".py"
    return "::".join([path, *cls_parts, case.get("name", "")])


def outcomes(junit: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    if not junit.exists():
        return result
    for case in ET.parse(junit).iter("testcase"):
        status = "passed"
        for child in case:
            if child.tag in ("failure", "error"):
                status = "failed"
            elif child.tag == "skipped":
                status = "skipped"
        result[test_id(case)] = status
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--junit", type=Path, required=True)
    ap.add_argument("--f2p", type=Path, required=True)
    ap.add_argument("--p2p", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()

    res = outcomes(a.junit)
    f2p = json.loads(a.f2p.read_text())
    p2p = json.loads(a.p2p.read_text())
    f2p_passed = [t for t in f2p if res.get(t) == "passed"]
    p2p_broken = [t for t in p2p if res.get(t) != "passed"]

    if p2p_broken:
        reward = 0.0
    else:
        reward = round(len(f2p_passed) / len(f2p), 4) if f2p else 0.0

    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "reward.txt").write_text(f"{reward}\n")
    (a.out / "grading.json").write_text(json.dumps({
        "reward": reward,
        "fail_to_pass": {"total": len(f2p), "passed": len(f2p_passed),
                         "failing": [t for t in f2p if t not in f2p_passed]},
        "pass_to_pass": {"total": len(p2p), "broken": p2p_broken[:50],
                         "broken_count": len(p2p_broken)},
    }, indent=2))
    print(f"reward={reward} f2p={len(f2p_passed)}/{len(f2p)} p2p_broken={len(p2p_broken)}")


if __name__ == "__main__":
    main()
