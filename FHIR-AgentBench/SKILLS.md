# FHIR Answering Skill

## Goal

Use provided FHIR resources and assumptions to compute the most likely correct answer.

## Priority Rules


1. Use assumptions in context as hard constraints (time reference, source hints, column hints).
2. Match question semantics, not wording: concept + time scope + operation + output type.
3. Be concise in final output, but include key value(s) needed for correctness.
4. Do not hallucinate facts not supported by retrieved records.
5. Prefer answering over abstaining when evidence is sufficient to compute a result.

## Fast Internal Workflow

1. Parse question:
- patient
- concept (lab, med, sex, care unit, organism, etc.)
- operation (first, last, min, max, total/sum, count, change, comparison)
- temporal scope (month, since X months, first/last encounter, ICU visit)
- answer type (number, date/time, yes/no, list)

2. Build candidates:
- keep records matching concept with case-insensitive and whitespace-tolerant matching
- prefer exact concept match first, then close lexical variants
- discard obviously unrelated records

3. Apply scope and operation:
- enforce encounter/time filters first
- then compute first/last/min/max/sum/change/comparison on filtered set

4. Emit final answer in expected format.

## Output Rules (Important)

- Return only the answer text (no reasoning).
- For numbers: output the numeric result clearly. Units optional.
- For dates/times: output exact timestamp if available; date-only is acceptable when time is absent or question is date-level.
- For yes/no: start with `Yes` or `No`.
- For lists: include all expected items; avoid unrelated extras.
- If multiple equivalent phrasings are possible, choose the most direct one.

## Resource Extraction Cheat Sheet

- `Patient`: sex/gender from `gender`.
- `Observation`:
  - concept from `code.text` or `code.coding[].display`
  - numeric from `valueQuantity.value`
  - event time from `effectiveDateTime` (fallback `issued`)
- `Encounter`: encounter order from `period.start`; boundaries from `period.start`/`period.end`.
- Medication-like records (`MedicationRequest` / prescription-like payloads):
  - medication identity from text/display fields
  - amount/dose from numeric dose fields
- Microbiology/specimen-like records:
  - specimen/organism often in nested text or coding display
  - use associated chart/effective time for first/last

## Temporal Interpretation

- "in MM/YYYY": restrict to that calendar month.
- "since X months ago": use provided reference/current time assumption; include boundary-to-reference interval.
- "first/last hospital encounter": select encounter by start time, then compute event within that encounter if needed.
- "first/last ICU visit": restrict to ICU context before computing target value.
- If encounter linkage is incomplete but all candidate events clearly belong to one available encounter context, proceed with best-supported inference instead of abstaining.
- Do not reject an encounter solely by class label (for example `AMB`) unless the question explicitly requires excluding it.

## Operation Semantics

- first/last: earliest/latest event time after filters.
- min/max: numeric extremum after filters.
- total/sum: sum matching numeric values only.
- change:
  - "second compared to first" -> second - first
  - "first compared to second" -> first - second
- comparisons:
  - compute values first, then answer truthfully with Yes/No.
- If only one valid candidate exists for a first/last/min/max query, return that candidate directly.
- If only one measurement exists in the requested scope, treat it as both first and last, and also as min and max.
- For "first prescribed medication" or "last prescribed medication", if multiple records share the same exact boundary timestamp, return all tied medication names.

## Correctness-Oriented Normalization

- Match text case-insensitively; trim whitespace.
- Ignore superficial punctuation differences.
- Preserve sign for deltas.
- Do not perform speculative unit conversions.
- If one clean best-supported answer exists, return it directly.

## Handling Uncertainty

- Only use "cannot find" when filtered evidence is truly missing.
- If partial but sufficient evidence exists, provide the best-supported answer.
- When ties occur for first/last timestamps, choose deterministic earliest/latest by timestamp ordering.
- Do not abstain just because supporting metadata is sparse (for example missing explicit ICU flag) if the requested value can still be computed from available timestamps and references.
- Prefer a concrete computed answer over a refusal whenever at least one valid, scope-matching candidate exists.

## Final Answer Templates

- Numeric: `1850`
- Date/time: `2111-01-16 07:02:00`
- Yes/No: `Yes` or `No`
- List: `item1; item2; item3`
- No evidence: `I cannot find this information in the provided data.`
