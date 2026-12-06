#!/bin/bash
# Fast validation loop used by the factory before packaging (one container, three phases).
#  1. base   : hidden feature tests + existing suite on the untouched base commit
#  2. oracle : same, after applying the reference patch
#  3. mutants: feature tests against deliberately broken copies of the reference solution
set -u
cd /app
OUT=/stage/out
mkdir -p "$OUT"
cp /stage/feature/*.py tests/

python -m pytest tests -p no:cacheprovider -q --continue-on-collection-errors --junitxml="$OUT/base.xml" > "$OUT/base.log" 2>&1
echo "base exit=$?"

if ! git apply --whitespace=nowarn /stage/solution.patch 2> "$OUT/apply.log"; then
  echo "APPLY_FAILED"; exit 3
fi
python -m pytest tests -p no:cacheprovider -q --continue-on-collection-errors --junitxml="$OUT/oracle.xml" > "$OUT/oracle.log" 2>&1
echo "oracle exit=$?"

if [ -d /stage/mutants ]; then
  python /stage/run_mutants.py /stage/mutants "$OUT/mutation.json"
fi
