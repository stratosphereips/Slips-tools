# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v1`, temperature 0)
- **Aspects:** cause, risk
- **Incidents compared:** 67 (all 11 models judged on every aspect)
- **Categories:** Malware 62, Normal 5

## Overall

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| Qwen3-0.6B FT | 17.37 | 12.73 | 30.10 | 5.02 | 15.3% | 4.29 |
| Qwen3.5-0.8B FT | 16.72 | 13.07 | 29.79 | 4.97 | 11.6% | 4.79 |
| GPT-4o | 16.61 | 13.01 | 29.63 | 4.94 | 16.2% | 4.83 |
| Qwen3.5-0.8B FT q4_k_m nosys | 16.61 | 12.85 | 29.46 | 4.91 | 10.2% | 4.93 |
| Qwen3.5-0.8B FT q8_0 nosys | 16.37 | 13.00 | 29.37 | 4.90 | 10.4% | 5.35 |
| GPT-4o-mini | 16.37 | 12.84 | 29.21 | 4.87 | 9.5% | 5.62 |
| Qwen3.5-0.8B FT q5_k_m nosys | 16.13 | 12.63 | 28.76 | 4.79 | 8.8% | 6.06 |
| Qwen2.5 1.5B FT | 16.15 | 12.36 | 28.51 | 4.75 | 9.6% | 5.69 |
| Qwen3-0.6B FT q4_k_m nosys | 14.96 | 12.31 | 27.27 | 4.54 | 2.4% | 7.80 |
| Qwen3-0.6B FT q5_k_m nosys | 14.67 | 12.19 | 26.87 | 4.48 | 3.1% | 8.29 |
| Qwen3-0.6B FT q8_0 nosys | 14.64 | 12.06 | 26.70 | 4.45 | 3.0% | 8.34 |

## Cause — per criterion (mean, 1-10)

| Model | evidence_grounding | cause_specificity | alternative_hypotheses | Total |
|---|---|---|---|---|
| Qwen3-0.6B FT | 5.37 | 6.93 | 5.07 | 17.37 |
| Qwen3.5-0.8B FT | 5.15 | 6.66 | 4.91 | 16.72 |
| Qwen3.5-0.8B FT q4_k_m nosys | 5.07 | 6.58 | 4.96 | 16.61 |
| GPT-4o | 5.00 | 6.63 | 4.99 | 16.61 |
| Qwen3.5-0.8B FT q8_0 nosys | 5.00 | 6.25 | 5.12 | 16.37 |
| GPT-4o-mini | 5.09 | 6.31 | 4.97 | 16.37 |
| Qwen2.5 1.5B FT | 5.09 | 6.27 | 4.79 | 16.15 |
| Qwen3.5-0.8B FT q5_k_m nosys | 4.93 | 6.15 | 5.06 | 16.13 |
| Qwen3-0.6B FT q4_k_m nosys | 4.34 | 5.75 | 4.87 | 14.96 |
| Qwen3-0.6B FT q5_k_m nosys | 4.07 | 5.75 | 4.85 | 14.67 |
| Qwen3-0.6B FT q8_0 nosys | 4.16 | 5.69 | 4.79 | 14.64 |

## Risk — per criterion (mean, 1-10)

| Model | risk_calibration | actionability | business_impact | Total |
|---|---|---|---|---|
| Qwen3.5-0.8B FT | 6.84 | 2.48 | 3.76 | 13.07 |
| GPT-4o | 6.60 | 2.51 | 3.91 | 13.01 |
| Qwen3.5-0.8B FT q8_0 nosys | 6.72 | 2.57 | 3.72 | 13.00 |
| Qwen3.5-0.8B FT q4_k_m nosys | 6.36 | 2.60 | 3.90 | 12.85 |
| GPT-4o-mini | 6.60 | 2.55 | 3.69 | 12.84 |
| Qwen3-0.6B FT | 6.51 | 2.40 | 3.82 | 12.73 |
| Qwen3.5-0.8B FT q5_k_m nosys | 6.31 | 2.61 | 3.70 | 12.63 |
| Qwen2.5 1.5B FT | 6.28 | 2.28 | 3.79 | 12.36 |
| Qwen3-0.6B FT q4_k_m nosys | 6.28 | 2.33 | 3.70 | 12.31 |
| Qwen3-0.6B FT q5_k_m nosys | 6.27 | 2.28 | 3.64 | 12.19 |
| Qwen3-0.6B FT q8_0 nosys | 6.36 | 2.22 | 3.48 | 12.06 |

## Malware incidents (62)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| Qwen3-0.6B FT | 17.40 | 12.66 | 30.06 | 5.01 | 15.0% | 4.31 |
| Qwen3.5-0.8B FT | 16.71 | 13.08 | 29.79 | 4.97 | 12.5% | 4.77 |
| GPT-4o | 16.68 | 12.95 | 29.63 | 4.94 | 16.7% | 4.81 |
| Qwen3.5-0.8B FT q4_k_m nosys | 16.68 | 12.79 | 29.47 | 4.91 | 8.9% | 4.94 |
| Qwen3.5-0.8B FT q8_0 nosys | 16.48 | 12.98 | 29.47 | 4.91 | 11.2% | 5.28 |
| GPT-4o-mini | 16.39 | 12.74 | 29.13 | 4.85 | 7.3% | 5.83 |
| Qwen3.5-0.8B FT q5_k_m nosys | 16.26 | 12.68 | 28.94 | 4.82 | 9.5% | 5.91 |
| Qwen2.5 1.5B FT | 16.16 | 12.42 | 28.58 | 4.76 | 10.4% | 5.49 |
| Qwen3-0.6B FT q4_k_m nosys | 14.95 | 12.29 | 27.24 | 4.54 | 2.6% | 7.91 |
| Qwen3-0.6B FT q5_k_m nosys | 14.56 | 12.27 | 26.84 | 4.47 | 2.8% | 8.38 |
| Qwen3-0.6B FT q8_0 nosys | 14.69 | 12.05 | 26.74 | 4.46 | 3.2% | 8.35 |

## Normal incidents (5)

| Model | Cause (/30) | Risk (/30) | Combined (/60) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|---|---|
| Qwen3-0.6B FT | 17.00 | 13.60 | 30.60 | 5.10 | 20.0% | 4.10 |
| GPT-4o-mini | 16.20 | 14.00 | 30.20 | 5.03 | 36.7% | 3.00 |
| Qwen3.5-0.8B FT | 16.80 | 13.00 | 29.80 | 4.97 | 0.0% | 5.00 |
| GPT-4o | 15.80 | 13.80 | 29.60 | 4.93 | 10.0% | 5.00 |
| Qwen3.5-0.8B FT q4_k_m nosys | 15.80 | 13.60 | 29.40 | 4.90 | 26.7% | 4.80 |
| Qwen3.5-0.8B FT q8_0 nosys | 15.00 | 13.20 | 28.20 | 4.70 | 0.0% | 6.20 |
| Qwen3-0.6B FT q4_k_m nosys | 15.00 | 12.60 | 27.60 | 4.60 | 0.0% | 6.40 |
| Qwen2.5 1.5B FT | 16.00 | 11.60 | 27.60 | 4.60 | 0.0% | 8.20 |
| Qwen3-0.6B FT q5_k_m nosys | 16.00 | 11.20 | 27.20 | 4.53 | 6.7% | 7.20 |
| Qwen3.5-0.8B FT q5_k_m nosys | 14.60 | 12.00 | 26.60 | 4.43 | 0.0% | 7.90 |
| Qwen3-0.6B FT q8_0 nosys | 14.00 | 12.20 | 26.20 | 4.37 | 0.0% | 8.20 |

