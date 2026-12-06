#!/bin/bash
# Verifier for a task-factory task. Always (re)writes /logs/verifier/reward.txt.
# Reward rule: any pass_to_pass test fails -> 0.0; else share of fail_to_pass tests that pass.
set -u
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /app || exit 0

# Existing tests are restored from the base commit so a solver cannot weaken them.
git checkout -q HEAD -- tests/ 2>/dev/null || true
# Hidden feature tests are copied in only now; the solver never sees them.
cp /tests/feature/*.py tests/

python -m pytest tests -p no:cacheprovider -q --continue-on-collection-errors \
  --junitxml=/logs/verifier/junit.xml > /logs/verifier/pytest.log 2>&1
tail -5 /logs/verifier/pytest.log

python /tests/grade.py \
  --junit /logs/verifier/junit.xml \
  --f2p /tests/fail_to_pass.json \
  --p2p /tests/pass_to_pass.json \
  --out /logs/verifier || echo 0 > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
