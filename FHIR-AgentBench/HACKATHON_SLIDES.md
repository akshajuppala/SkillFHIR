# Skill-Augmented FHIR QA
## Visual-First Hackathon Deck

Team: _[Add names]_  
Date: _[Add date]_

---

## What We Changed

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

---

## A/B Setup (Paired)

```mermaid
flowchart TB
    S[Same question set] --> W0[Without skills]
    S --> W1[With skills]
    W0 --> C0[Correct / Incorrect]
    W1 --> C1[Correct / Incorrect]
    C0 --> P[Paired comparison]
    C1 --> P
```

---

## Anthropic Result

```text
Accuracy
Without skills  0.7633  ███████████████████████████████
With skills     0.7900  ████████████████████████████████
Delta          +0.0267
```

- Runs: `3`
- Paired outcomes: `300`
- Wins/Losses (with vs without): `16 / 8`

---

## Gemini Result

```text
Accuracy
Without skills  0.9000  ████████████████████████████████████
With skills     0.9333  █████████████████████████████████████
Delta          +0.0333
```

- Runs: `2`
- Paired outcomes: `60`
- Wins/Losses (with vs without): `2 / 0`

---

## Combined View

```mermaid
xychart-beta
    title "Accuracy Lift with SKILLS.md"
    x-axis ["Anthropic", "Gemini"]
    y-axis "Delta Accuracy" 0 --> 0.04
    bar [0.0267, 0.0333]
```

**Both providers improved with skills.**

---

## Why It Helped

```mermaid
mindmap
  root((SKILLS Impact))
    Better operation handling
      first/last
      min/max
      signed change
    Better temporal scope
      month windows
      encounter scope
    Fewer unnecessary abstentions
```

---

## Key Message

```text
Lightweight task-specific prompt scaffolding
=> +2.67 to +3.33 accuracy points
=> Consistent directional gain across providers
```

---

## Risks / Limits

```text
- Different sample sizes per provider
- CI still wide on smaller Gemini runs
- Prompting helps, but not a replacement for stronger grounding
```

---

## Next 24 Hours

```mermaid
flowchart LR
    A[Scale Gemini sample size] --> B[Tighter confidence interval]
    B --> C[Category breakdown]
    C --> D[Final leaderboard]
```

---

## Backup Slide: Repro

```bash
python scripts/analyze_skills_ab_results.py --manifest output/ab_experiments/manifest.csv
python scripts/analyze_skills_ab_results.py --manifest output/ab_experiments_gemini_fast3/manifest.csv
```
