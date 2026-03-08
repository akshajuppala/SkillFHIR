Answer the clinical question using available FHIR data access in this environment.

Question:
{{question}}

Context:
- Patient FHIR ID: `{{patient_fhir_id}}`
- Assumption: `{{assumption}}`

Requirements:
1. Provide a concise final answer to the question.
2. Save your final answer to `/logs/agent/answer.txt`.
3. Also print the same final answer to stdout.

If the answer cannot be determined from available data, clearly say so.
