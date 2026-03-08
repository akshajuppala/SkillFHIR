# SKILLS A/B Experiment Report

## Experimental Setup
- Manifest: `/Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/manifest.csv`
- Number of paired runs: **3**
- Total paired question outcomes: **300**

## Pooled Results
- With skills accuracy: **0.7900**
- Without skills accuracy: **0.7633**
- Delta (with - without): **+0.0267**
- 95% bootstrap CI for delta: **[-0.0033, +0.0600]**
- Paired wins/losses: with-only-correct=16, without-only-correct=8, both-correct=221, both-wrong=55
- McNemar exact p-value: **0.151590**

## Per-Run Results
| run_id | n | with_accuracy | without_accuracy | delta_accuracy | delta_ci_low | delta_ci_high | with_only_correct | without_only_correct | both_correct | both_wrong | mcnemar_pvalue | with_eval | without_eval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-03-07_17-02-48_run01 | 100 | 0.79 | 0.76 | 0.03 | -0.03 | 0.09 | 6 | 3 | 73 | 18 | 0.5078125 | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run01_with_skills_anthropic_claude-sonnet-4-20250514_results_eval.json | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run01_without_skills_anthropic_claude-sonnet-4-20250514_results_eval.json |
| 2026-03-07_17-02-48_run02 | 100 | 0.79 | 0.76 | 0.03 | -0.02 | 0.08 | 5 | 2 | 74 | 19 | 0.453125 | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run02_with_skills_anthropic_claude-sonnet-4-20250514_results_eval.json | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run02_without_skills_anthropic_claude-sonnet-4-20250514_results_eval.json |
| 2026-03-07_17-02-48_run03 | 100 | 0.79 | 0.77 | 0.02 | -0.03 | 0.08 | 5 | 3 | 74 | 18 | 0.7265625 | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run03_with_skills_anthropic_claude-sonnet-4-20250514_results_eval.json | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments/eval/2026-03-07_17-02-48_run03_without_skills_anthropic_claude-sonnet-4-20250514_results_eval.json |

## Files for Presentation
- `per_run_summary.csv`
- `paired_question_outcomes.csv`
- `with_skills_wins.csv`
- `with_skills_losses.csv`
- `pooled_summary.json`
