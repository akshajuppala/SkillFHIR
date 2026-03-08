#!/bin/bash
set -euo pipefail

mkdir -p /logs/agent

uv run /solution/run_answer_generation_benchmark.py \
  --input /solution/questions.json \
  --output /logs/agent/answers.json \
  --model "${ANSWER_MODEL:-anthropic/claude-sonnet-4-20250514}" \
  --limit "${QUESTION_LIMIT:-50}" \
  --random "${RANDOM_SAMPLE:-true}"

# Also print a compact summary for agent log visibility
python3 - <<'PY'
import json
from pathlib import Path
p = Path('/logs/agent/answers.json')
if p.exists():
    rows = json.loads(p.read_text())
    ok = sum(1 for r in rows if r.get('agent_answer'))
    print(f'Generated answers: {ok}/{len(rows)}')
else:
    print('No answers.json generated')
PY
