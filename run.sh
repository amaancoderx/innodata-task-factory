#!/usr/bin/env bash
# One command, end to end: install, build every task through the factory gates, run Harbor's
# nop/oracle matrix on every packaged task, write evidence/REPORT.md.
# Needs: Python 3.12+, git, a running Docker daemon.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
if [ -x .venv/bin/python ]; then PY=.venv/bin/python; else PY=.venv/Scripts/python.exe; fi
"$PY" -m pip install -q -r requirements.txt

export PYTHONUTF8=1
"$PY" -m factory all "$@"
