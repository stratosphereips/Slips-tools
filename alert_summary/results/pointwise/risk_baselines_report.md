# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v1`, temperature 0)
- **Aspects:** cause, risk
- **Incidents compared:** 67 (all 5 models judged on every aspect)
- **Categories:** Malware 62, Normal 5

## Overall

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| GPT-4o | 16.61 | 13.01 | 29.63 | 4.94 | 36.6% | 2.00 |
| GPT-4o-mini | 16.37 | 12.84 | 29.21 | 4.87 | 26.6% | 2.31 |
| Qwen2.5 1.5B FT | 16.15 | 12.36 | 28.51 | 4.75 | 29.6% | 2.40 |
| Qwen2.5 3B | 12.33 | 12.31 | 24.64 | 4.11 | 5.7% | 4.05 |
| Qwen2.5 1.5B | 12.91 | 11.04 | 23.96 | 3.99 | 1.5% | 4.25 |

## Cause — per criterion (mean, 1-10)

| Model | evidence_grounding | cause_specificity | alternative_hypotheses | Total |
|---|---|---|---|---|
| GPT-4o | 5.00 | 6.63 | 4.99 | 16.61 |
| GPT-4o-mini | 5.09 | 6.31 | 4.97 | 16.37 |
| Qwen2.5 1.5B FT | 5.09 | 6.27 | 4.79 | 16.15 |
| Qwen2.5 1.5B | 4.00 | 4.69 | 4.22 | 12.91 |
| Qwen2.5 3B | 3.43 | 4.85 | 4.04 | 12.33 |

## Risk — per criterion (mean, 1-10)

| Model | risk_calibration | actionability | business_impact | Total |
|---|---|---|---|---|
| GPT-4o | 6.60 | 2.51 | 3.91 | 13.01 |
| GPT-4o-mini | 6.60 | 2.55 | 3.69 | 12.84 |
| Qwen2.5 1.5B FT | 6.28 | 2.28 | 3.79 | 12.36 |
| Qwen2.5 3B | 5.99 | 2.55 | 3.78 | 12.31 |
| Qwen2.5 1.5B | 4.91 | 2.67 | 3.46 | 11.04 |

## Malware incidents (62)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| GPT-4o | 16.68 | 12.95 | 29.63 | 4.94 | 38.7% | 1.99 |
| GPT-4o-mini | 16.39 | 12.74 | 29.13 | 4.85 | 23.1% | 2.37 |
| Qwen2.5 1.5B FT | 16.16 | 12.42 | 28.58 | 4.76 | 30.4% | 2.33 |
| Qwen2.5 3B | 12.37 | 12.21 | 24.58 | 4.10 | 6.2% | 4.09 |
| Qwen2.5 1.5B | 12.92 | 11.06 | 23.98 | 4.00 | 1.6% | 4.22 |

## Normal incidents (5)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| GPT-4o-mini | 16.20 | 14.00 | 30.20 | 5.03 | 70.0% | 1.50 |
| GPT-4o | 15.80 | 13.80 | 29.60 | 4.93 | 10.0% | 2.10 |
| Qwen2.5 1.5B FT | 16.00 | 11.60 | 27.60 | 4.60 | 20.0% | 3.20 |
| Qwen2.5 3B | 11.80 | 13.60 | 25.40 | 4.23 | 0.0% | 3.60 |
| Qwen2.5 1.5B | 12.80 | 10.80 | 23.60 | 3.93 | 0.0% | 4.60 |

