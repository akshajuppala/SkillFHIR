# Results: Skill-Augmented FHIR Answering

We evaluated whether adding a structured `SKILLS.md` prompt improves answer correctness for FHIR-grounded QA. We ran paired A/B experiments where each question was answered twice under identical settings (same model, same sampled questions, same retrieval context), with the only change being skill guidance enabled vs disabled. Across Anthropic Claude Sonnet 4, skills improved pooled accuracy from **0.7633 to 0.7900** (**+2.67 points**, 3 runs x 100 questions), with 16 paired wins vs 8 losses. Across Gemini 2.0 Flash, skills improved pooled accuracy from **0.9000 to 0.9333** (**+3.33 points**, 2 runs x 30 questions), with 2 paired wins vs 0 losses. Overall, both providers showed consistent directional uplift, indicating that lightweight task-specific reasoning scaffolds can improve correctness in clinical FHIR QA.

## One-Line Headline

Adding `SKILLS.md` improved correctness on both providers, yielding a repeatable **~2.5-3.5 point accuracy gain** in our current benchmark runs.
