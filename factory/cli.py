"""Command line: python -m factory <command>.

    build      generation records -> validated Harbor task packages (+ evidence/)
    harbor     run Harbor's nop and oracle checks on every packaged task
    report     write evidence/REPORT.md from the latest results
    all        build, harbor, report
"""

from __future__ import annotations

import argparse
import sys

from . import harbor_check, pipeline, report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="factory", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "harbor", "report", "all"])
    ap.add_argument("--only", nargs="*", help="task ids to process (default: all)")
    ap.add_argument("--config", default=None, help="path to factory.toml")
    a = ap.parse_args(argv)
    cfg = pipeline.load_config() if a.config is None else pipeline.load_config(__import__("pathlib").Path(a.config))

    ok = True
    if a.command in ("build", "all"):
        results = pipeline.run(cfg, a.only)
        ok &= all(r.status == "accepted" for r in results)
    if a.command in ("harbor", "all"):
        ok &= harbor_check.run_all(cfg, a.only)
    if a.command in ("report", "all"):
        report.write(cfg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
