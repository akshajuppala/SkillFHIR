#!/bin/bash
# Generate answers using ground-truth FHIR data (no agent retrieval).
# Uses true_fhir_ids from the dataset to fetch FHIR resources, then calls LLM for answer generation.
# Output format matches run_agent.py for evaluation compatibility.

model="anthropic/claude-sonnet-4-20250514"
# Use model name with slash replaced for output filename
model_safe=$(echo "$model" | sed 's|/|_|g')
# Include timestamp so each run writes to a new file
timestamp=$(date +%Y-%m-%d_%H-%M-%S)
python3 run_answer_generation.py \
  --model "$model" \
  --input final_dataset/questions_answers_sql_fhir.csv \
  --output output/without_skills/answer_generation_ground_truth_${model_safe}_${timestamp}_results.json \
  --limit 20 \
  --random \
  --save_interval 5
