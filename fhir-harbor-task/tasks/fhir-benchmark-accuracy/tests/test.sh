#!/bin/bash
set -euo pipefail

mkdir -p /logs/verifier

set +e
uv run /tests/evaluate_accuracy.py > /logs/verifier/test_output.log 2>&1
STATUS=$?
set -e

cat /logs/verifier/test_output.log || true

if [ ! -f /logs/verifier/reward.txt ]; then
  echo 0.0 > /logs/verifier/reward.txt
fi

# Harbor reads reward files; avoid failing on script exit differences.
exit 0
