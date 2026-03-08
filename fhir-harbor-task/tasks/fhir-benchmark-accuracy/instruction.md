Run the FHIR answer-generation benchmark pipeline and evaluate answer accuracy.

Task objective:
1. Generate answers for benchmark questions by:
   - reading question + context + true FHIR resource IDs,
   - fetching those FHIR resources from the configured Cloud Healthcare FHIR store,
   - calling the configured LLM to produce answer text.
2. Evaluate generated answer texts against ground truth and report benchmark accuracy.

Expected artifacts:
- `/logs/agent/answers.json` from the generation step
- `/logs/verifier/reward.json` and `/logs/verifier/reward.txt` from evaluation

The oracle solution executes this end-to-end pipeline automatically.
