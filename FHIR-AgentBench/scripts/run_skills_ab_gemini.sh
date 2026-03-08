#!/bin/bash
# Run paired A/B experiments (with vs without skills) using a Gemini model.

set -euo pipefail

model="${MODEL:-gemini/gemini-2.0-flash}"
eval_model="${EVAL_MODEL:-gemini/gemini-2.0-flash}"
num_runs="${NUM_RUNS:-2}"
limit="${LIMIT:-100}"
skills_file="${SKILLS_FILE:-SKILLS.md}"
output_root="${OUTPUT_ROOT:-output/ab_experiments_gemini}"
max_items_per_type="${MAX_ITEMS_PER_TYPE:-20}"

source .venv/bin/activate

python scripts/run_skills_ab_experiments.py \
  --model "$model" \
  --eval_model "$eval_model" \
  --num_runs "$num_runs" \
  --limit "$limit" \
  --max_items_per_type "$max_items_per_type" \
  --random \
  --skills_file "$skills_file" \
  --output_root "$output_root"
