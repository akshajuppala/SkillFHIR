# Skill-Augmented FHIR QA
## Google Slides Build Guide (Color Version)

Use this to quickly build a polished deck in Google Slides.

## Theme (Use These Colors)

- Background gradient: `#0F172A` -> `#111827` (deep navy)
- Primary accent: `#22D3EE` (cyan)
- Secondary accent: `#A78BFA` (violet)
- Positive metric: `#34D399` (green)
- Neutral metric: `#93C5FD` (light blue)
- Warning/limit: `#F59E0B` (amber)
- Text primary: `#F8FAFC`
- Text secondary: `#CBD5E1`

Recommended fonts:
- Title: Poppins Semibold
- Body: Inter Regular
- Numbers: JetBrains Mono Semibold

---

## Slide 1 - Title

**Title:** Skill-Augmented FHIR QA  
**Subtitle:** Prompt scaffolding for measurable correctness gains  
**Footer:** Team names + hackathon name + date

**Visual layout:**
- Left: title/subtitle.
- Right: circle + icon cluster (medical + AI).
- Add a cyan/violet glow shape behind subtitle.

**Script (1 line):**  
"We improved FHIR question-answer correctness by adding a structured skill prompt, without changing retrieval."

---

## Slide 2 - What Changed (Pipeline)

**Title:** What We Changed

Paste this Mermaid in supporting docs, then screenshot/export:

```mermaid
flowchart LR
    Q[Question + FHIR resources] --> A[Base prompt]
    Q --> B[Base prompt + SKILLS.md]
    A --> O1[Answer]
    B --> O2[Answer]
    O1 --> E[Same evaluator]
    O2 --> E
    E --> M[Answer correctness]
```

**Visual styling in Slides:**
- A/B branch cards in cyan/violet.
- Final metric box in green.
- Minimal text labels only.

**Script:**  
"We ran a clean A/B test: same data and evaluator, only prompt skills toggled."

---

## Slide 3 - Experimental Design

**Title:** Paired A/B Design

**Content blocks (3 cards):**
- Card 1: Same model, same sampled questions
- Card 2: With skills vs without skills
- Card 3: Compare correctness per question

**Small diagram:** split arrow from one dataset into two conditions.

**Script:**  
"Pairing each question across both settings controls for question difficulty and gives a fair delta."

---

## Slide 4 - Anthropic Results

**Title:** Anthropic (Claude Sonnet 4)

**Big numbers row:**
- With skills: `0.7900` (green)
- Without skills: `0.7633` (light blue)
- Delta: `+0.0267` (green badge)

**Mini stats chips:**
- Runs: `3`
- Paired outcomes: `300`
- Wins/Losses: `16 / 8`

**Chart recommendation:**
- Two vertical bars with delta arrow.
- Use `#34D399` for with-skills, `#93C5FD` for without-skills.

**Script:**  
"Anthropic shows a +2.67 point gain with skills across 300 paired outcomes."

---

## Slide 5 - Gemini Results

**Title:** Gemini (2.0 Flash)

**Big numbers row:**
- With skills: `0.9333` (green)
- Without skills: `0.9000` (light blue)
- Delta: `+0.0333` (green badge)

**Mini stats chips:**
- Runs: `2`
- Paired outcomes: `60`
- Wins/Losses: `2 / 0`

**Script:**  
"Gemini also improves by +3.33 points with skills, same direction as Anthropic."

---

## Slide 6 - Combined Comparison

**Title:** Cross-Model Uplift

Use this simple grouped chart:
- X-axis: Anthropic, Gemini
- Y-axis: Delta accuracy
- Bars: `+0.0267`, `+0.0333`

**Visual tip:**
- Add a horizontal reference line at `0`.
- Label both bars directly with values.

**Script:**  
"Both providers move in the same positive direction, around +2.5 to +3.5 points."

---

## Slide 7 - More Data Points (Run Trend)

**Title:** Run-by-Run Stability

Build a line chart from:
- `output/presentation_data/run_level_metrics.csv`

Plot:
- X-axis: `run_id` (ordered)
- Y-axis: `delta_accuracy`
- Series/color by `provider`

Expected points:
- Anthropic deltas: `+0.03, +0.03, +0.02`
- Gemini deltas: `+0.0333, +0.0333`

**Visual tip:**
- Add point labels.
- Add horizontal baseline at `0`.

**Script:**  
"The uplift is not a one-off; it is stable across repeated runs."

---

## Slide 8 - Paired Outcomes (More Evidence)

**Title:** Paired Wins vs Losses

Use stacked bars per provider:
- With-only-correct
- Without-only-correct
- Both-correct
- Both-wrong

Data source:
- `output/presentation_data/provider_pooled_metrics.csv`

Provider summary:
- Anthropic: wins `16`, losses `8`, both-correct `221`, both-wrong `55`
- Gemini: wins `2`, losses `0`, both-correct `54`, both-wrong `4`

**Script:**  
"Skills creates more wins than losses in paired comparisons for both providers."

---

## Slide 9 - Confidence Interval Plot

**Title:** Effect Size with Uncertainty

Make a horizontal error-bar chart:
- Point: `delta_accuracy`
- Error bar: [`delta_ci_low`, `delta_ci_high`]
- One row per provider

Data source:
- `output/presentation_data/provider_pooled_metrics.csv`

**Script:**  
"Both point estimates are positive, with uncertainty shown explicitly."

---

## Slide 10 - Resource-Type Heatmap (Interesting Slide)

**Title:** Where Skills Help Most

Create a heatmap:
- Rows: resource types (`{Observation}`, `{Medication, MedicationRequest}`, etc.)
- Columns: `without_skills`, `with_skills`
- Facet by provider (Anthropic/Gemini)
- Value: mean `answer_correctness`

Data source:
- `output/presentation_data/resource_type_accuracy_aggregated.csv`

**Visual tip:**
- Use blue->green scale.
- Annotate cells with value.

**Script:**  
"This pinpoints the clinical question types where skill scaffolding adds the most value."

---

## Slide 11 - Why It Works

**Title:** Why Skills Helped

Use a 3-node diagram:
- Better operation logic (`first/last/min/max`)
- Better temporal scoping
- Fewer unnecessary abstentions

Color each node:
- Cyan, violet, green.

**Script:**  
"The skill prompt adds procedural guardrails exactly where baseline prompting often drifts."

---

## Slide 12 - Limits (Keep It Honest)

**Title:** Limitations

3 short bullets only:
- Smaller Gemini sample than Anthropic
- Some confidence intervals still wide
- Prompting helps, but doesn’t replace stronger grounding

Use amber icon badges for each bullet.

**Script:**  
"These are early but consistent gains; larger runs would tighten confidence."

---

## Slide 13 - Final Message

**Title:** Takeaway

Large center text:

`SKILLS.md -> +2.67 to +3.33 accuracy points`

Subtext:
"Same retrieval, same evaluator, better correctness."

CTA footer:
"Next: scale runs and category-level error analysis."

**Script:**  
"Prompt-level skill scaffolding was a fast, low-cost way to improve clinical QA reliability."

---

## 60-Second Backup Script

"We tested whether adding a structured SKILLS prompt improves FHIR QA correctness. We ran paired A/B experiments: same model, same sampled questions, same evaluator; only skills on vs off changed. On Anthropic, skills improved accuracy from 0.7633 to 0.7900, a +2.67 point gain over 300 paired outcomes. On Gemini, skills improved 0.9000 to 0.9333, a +3.33 point gain over 60 paired outcomes. The effect is consistent across providers, suggesting prompt-level task scaffolding is an effective reliability lever with minimal engineering overhead."
