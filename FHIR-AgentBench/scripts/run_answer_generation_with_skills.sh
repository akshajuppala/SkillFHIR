#!/bin/bash
# Generate answers using ground-truth FHIR data (no agent retrieval), with SKILLS guidance enabled.

model="anthropic/claude-sonnet-4-20250514"
skills_file="SKILLS.md"
# Use model name with slash replaced for output filename
model_safe=$(echo "$model" | sed 's|/|_|g')
# Include timestamp so each run writes to a new file
timestamp=$(date +%Y-%m-%d_%H-%M-%S)

python3 run_answer_generation.py \
  --model "$model" \
  --input final_dataset/questions_answers_sql_fhir.csv \
  --output output/with_skills/answer_generation_ground_truth_${model_safe}_${timestamp}_results.json \
  --use_skills \
  --skills_file "$skills_file" \
  --limit 20 \
  --random \
  --save_interval 5
