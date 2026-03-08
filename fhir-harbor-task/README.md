# FHIR Harbor Task Scaffold

This directory contains a Harbor-format scaffold for running a FHIR question-answering agent and evaluating it against ground truth.

## Included

- `template/`: Harbor task template files
- `scripts/generate_fhir_harbor_tasks.py`: Generate one task per CSV row
- `tasks/`: Generated task directories

## Workflow

1. Generate Harbor tasks from `FHIR-AgentBench/final_dataset/questions_answers_sql_fhir.csv`.
2. Run a task with an agent.
3. Verifier reads output from `/logs/agent/` and compares to ground truth.
4. Verifier writes score to `/logs/verifier/reward.txt` and `/logs/verifier/reward.json`.

## Generate tasks

```bash
python3 fhir-harbor-task/scripts/generate_fhir_harbor_tasks.py \
  --input FHIR-AgentBench/final_dataset/questions_answers_sql_fhir.csv \
  --output-dir fhir-harbor-task/tasks \
  --limit 10
```

## Run one task

Oracle sanity check:

```bash
uv run harbor run -p fhir-harbor-task/tasks/fhir-qa-<question_id> --agent oracle
```

Run with an installed agent:

```bash
uv run harbor run -p fhir-harbor-task/tasks/fhir-qa-<question_id> --agent terminus-2 --model anthropic/claude-sonnet-4-20250514
```

## Benchmark-Level Accuracy Task

A full pipeline task is also included at:

- `fhir-harbor-task/tasks/fhir-benchmark-accuracy`

It mirrors your previous flow:

1. Generate answers from question + context + `true_fhir_ids` by querying the FHIR store.
2. Evaluate answer correctness against `true_answer`.
3. Write benchmark reward to `/logs/verifier/reward.json` and `/logs/verifier/reward.txt`.

Run it with Oracle:

```bash
uv run harbor run -p fhir-harbor-task/tasks/fhir-benchmark-accuracy --agent oracle
```

Required environment variables:

- `ANTHROPIC_API_KEY`
- `FHIR_PROJECT_ID`
- `FHIR_LOCATION`
- `FHIR_DATASET_ID`
- `FHIR_STORE_ID`

Useful tuning vars (set in `task.toml` under `[verifier.env]`):

- `ANSWER_MODEL` (model used to generate answers)
- `JUDGE_MODEL` (model used for correctness scoring)
- `QUESTION_LIMIT` (e.g. `50` for faster runs)
- `RANDOM_SAMPLE` (`true` or `false`)

## Evaluation modes

Set in task `task.toml` under `[verifier.env]`:

- `EVAL_MODE = "llm"` (default): semantic correctness judged by LLM
- `EVAL_MODE = "exact"`: deterministic text/number matching

For `llm` mode in this scaffold, provide:

- `ANTHROPIC_API_KEY`
