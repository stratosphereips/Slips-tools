# Pointwise LLM-as-Judge Results

- **Judge:** `gpt-oss-120b` (rubric `pointwise-v2`, temperature 0)
- **Aspects:** summary
- **Incidents compared:** 47 (all 11 models judged on every aspect)
- **Categories:** Malware 45, Normal 2
- **Format penalty:** 28 summaries left template text unfilled (severity_assessment = 1; template text in an event line also caps evidence_coverage and translation_clarity at 3)

## Overall

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| Qwen3-0.6B FT q5_k_m nosys | 20.94 | 5.23 | 18.4% | 4.27 |
| GPT-4o-mini | 20.74 | 5.19 | 20.9% | 4.57 |
| Qwen3-0.6B FT q8_0 nosys | 19.89 | 4.97 | 18.4% | 5.12 |
| GPT-4o | 19.53 | 4.88 | 22.3% | 5.24 |
| Qwen3.5-0.8B FT q4_k_m nosys | 17.87 | 4.47 | 4.3% | 6.24 |
| Qwen2.5 1.5B FT | 17.49 | 4.37 | 7.1% | 6.27 |
| Qwen3.5-0.8B FT | 17.38 | 4.35 | 2.1% | 6.48 |
| Qwen3.5-0.8B FT q8_0 nosys | 17.06 | 4.27 | 2.1% | 6.82 |
| Qwen3-0.6B FT | 16.85 | 4.21 | 0.0% | 6.90 |
| Qwen3.5-0.8B FT q5_k_m nosys | 16.83 | 4.21 | 4.3% | 6.93 |
| Qwen3-0.6B FT q4_k_m nosys | 16.57 | 4.14 | 0.0% | 7.16 |

## Summary — per criterion (mean, 1-10)

| Model | evidence_coverage | severity_assessment | grouping_conciseness | translation_clarity | Total |
|---|---|---|---|---|---|
| Qwen3-0.6B FT q5_k_m nosys | 3.72 | 4.17 | 6.34 | 6.70 | 20.94 |
| GPT-4o-mini | 3.00 | 3.96 | 6.13 | 7.66 | 20.74 |
| Qwen3-0.6B FT q8_0 nosys | 3.47 | 4.09 | 5.83 | 6.51 | 19.89 |
| GPT-4o | 3.21 | 3.98 | 5.66 | 6.68 | 19.53 |
| Qwen3.5-0.8B FT q4_k_m nosys | 2.91 | 3.40 | 5.15 | 6.40 | 17.87 |
| Qwen2.5 1.5B FT | 2.79 | 3.49 | 5.09 | 6.13 | 17.49 |
| Qwen3.5-0.8B FT | 2.57 | 3.49 | 4.94 | 6.38 | 17.38 |
| Qwen3.5-0.8B FT q8_0 nosys | 2.77 | 3.38 | 4.68 | 6.23 | 17.06 |
| Qwen3-0.6B FT | 2.98 | 3.32 | 4.72 | 5.83 | 16.85 |
| Qwen3.5-0.8B FT q5_k_m nosys | 2.53 | 3.38 | 4.64 | 6.28 | 16.83 |
| Qwen3-0.6B FT q4_k_m nosys | 3.51 | 1.68 | 5.57 | 5.81 | 16.57 |

## Malware incidents (45)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| Qwen3-0.6B FT q5_k_m nosys | 21.47 | 5.37 | 19.3% | 4.10 |
| GPT-4o-mini | 20.82 | 5.21 | 21.9% | 4.67 |
| Qwen3-0.6B FT q8_0 nosys | 20.38 | 5.09 | 19.3% | 4.99 |
| GPT-4o | 19.04 | 4.76 | 18.9% | 5.43 |
| Qwen3.5-0.8B FT q4_k_m nosys | 18.20 | 4.55 | 4.4% | 6.26 |
| Qwen2.5 1.5B FT | 17.89 | 4.47 | 7.4% | 6.17 |
| Qwen3.5-0.8B FT | 17.53 | 4.38 | 2.2% | 6.61 |
| Qwen3.5-0.8B FT q8_0 nosys | 17.31 | 4.33 | 2.2% | 6.93 |
| Qwen3-0.6B FT | 17.22 | 4.31 | 0.0% | 6.81 |
| Qwen3.5-0.8B FT q5_k_m nosys | 17.13 | 4.28 | 4.4% | 6.93 |
| Qwen3-0.6B FT q4_k_m nosys | 16.93 | 4.23 | 0.0% | 7.10 |

## Normal incidents (2)

| Model | Summary (/40) | Mean /10 | Win rate | Mean rank |
|---|---|---|---|---|
| GPT-4o | 30.50 | 7.62 | 100.0% | 1.00 |
| GPT-4o-mini | 19.00 | 4.75 | 0.0% | 2.50 |
| Qwen3.5-0.8B FT | 14.00 | 3.50 | 0.0% | 3.50 |
| Qwen3.5-0.8B FT q8_0 nosys | 11.50 | 2.88 | 0.0% | 4.25 |
| Qwen3.5-0.8B FT q4_k_m nosys | 10.50 | 2.62 | 0.0% | 6.00 |
| Qwen3.5-0.8B FT q5_k_m nosys | 10.00 | 2.50 | 0.0% | 6.75 |
| Qwen3-0.6B FT q5_k_m nosys | 9.00 | 2.25 | 0.0% | 8.00 |
| Qwen3-0.6B FT q8_0 nosys | 9.00 | 2.25 | 0.0% | 8.00 |
| Qwen3-0.6B FT q4_k_m nosys | 8.50 | 2.12 | 0.0% | 8.50 |
| Qwen2.5 1.5B FT | 8.50 | 2.12 | 0.0% | 8.50 |
| Qwen3-0.6B FT | 8.50 | 2.12 | 0.0% | 9.00 |

