# SKILLS A/B Experiment Report

## Experimental Setup
- Manifest: `/Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments_gemini_fast3/manifest.csv`
- Number of paired runs: **2**
- Total paired question outcomes: **60**

## Pooled Results
- With skills accuracy: **0.9333**
- Without skills accuracy: **0.9000**
- Delta (with - without): **+0.0333**
- 95% bootstrap CI for delta: **[+0.0000, +0.0833]**
- Paired wins/losses: with-only-correct=2, without-only-correct=0, both-correct=54, both-wrong=4
- McNemar exact p-value: **0.500000**

## Per-Run Results
| run_id | n | with_accuracy | without_accuracy | delta_accuracy | delta_ci_low | delta_ci_high | with_only_correct | without_only_correct | both_correct | both_wrong | mcnemar_pvalue | with_eval | without_eval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-03-07_17-55-37_run01 | 30 | 0.9333333333333333 | 0.9 | 0.03333333333333333 | 0.0 | 0.1 | 1 | 0 | 27 | 2 | 1.0 | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments_gemini_fast3/eval/2026-03-07_17-55-37_run01_with_skills_gemini_gemini-2.0-flash_results_eval.json | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments_gemini_fast3/eval/2026-03-07_17-55-37_run01_without_skills_gemini_gemini-2.0-flash_results_eval.json |
| 2026-03-07_17-55-37_run02 | 30 | 0.9333333333333333 | 0.9 | 0.03333333333333333 | 0.0 | 0.1 | 1 | 0 | 27 | 2 | 1.0 | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments_gemini_fast3/eval/2026-03-07_17-55-37_run02_with_skills_gemini_gemini-2.0-flash_results_eval.json | /Users/akshaj/Downloads/SkillsBench_start/FHIR-AgentBench/output/ab_experiments_gemini_fast3/eval/2026-03-07_17-55-37_run02_without_skills_gemini_gemini-2.0-flash_results_eval.json |

## Files for Presentation
- `per_run_summary.csv`
- `paired_question_outcomes.csv`
- `with_skills_wins.csv`
- `with_skills_losses.csv`
- `pooled_summary.json`
