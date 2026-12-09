# Judge ratings (2026-11-18 09:41)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 120.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## test2

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 2.80 | 3.90 | 0.80 | 0.25 | 0.05 | 6 | 7 | 9 | 2 | 1 | 1 | 2 |
| few_shot_rules_v2 | 20 | 2.85 | 3.65 | 0.60 | 0.10 | 0.20 | 4 | 8 | 7 | 1 | 5 | 1 | 1 |
| few_shot_rules_v2_len | 20 | 2.80 | 3.70 | 0.80 | 0.20 | 0.05 | 7 | 7 | 7 | 2 | 5 | 2 | 2 |
| hybrid_v2 | 20 | 2.80 | 3.40 | 0.85 | 0.10 | 0.10 | 6 | 5 | 9 | 1 | 5 | 2 | 4 |
| pipeline_v2 | 20 | 2.45 | 3.15 | 1.00 | 0.05 | 0.00 | 3 | 9 | 12 | 1 | 8 | 2 | 3 |
| pipeline_critic_v2 | 20 | 2.60 | 3.20 | 0.90 | 0.15 | 0.05 | 3 | 9 | 12 | 1 | 8 | 4 | 4 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 2.80 | 3.90 | 0.80 | 0.25 | 0.05 | 6 | 7 | 9 | 2 | 1 | 1 | 2 |
| few_shot_rules_v2 | 20 | 2.85 | 3.65 | 0.60 | 0.10 | 0.20 | 4 | 8 | 7 | 1 | 5 | 1 | 1 |
| few_shot_rules_v2_len | 20 | 2.80 | 3.70 | 0.80 | 0.20 | 0.05 | 7 | 7 | 7 | 2 | 5 | 2 | 2 |
| hybrid_v2 | 20 | 2.80 | 3.40 | 0.85 | 0.10 | 0.10 | 6 | 5 | 9 | 1 | 5 | 2 | 4 |
| pipeline_v2 | 20 | 2.45 | 3.15 | 1.00 | 0.05 | 0.00 | 3 | 9 | 12 | 1 | 8 | 2 | 3 |
| pipeline_critic_v2 | 20 | 2.60 | 3.20 | 0.90 | 0.15 | 0.05 | 3 | 9 | 12 | 1 | 8 | 4 | 4 |

95% bootstrap intervals over stories:

- zero_shot: fit (2.5, 3.1); pass (0.0, 0.15)
- few_shot_rules_v2: fit (2.55, 3.151); pass (0.05, 0.4)
- few_shot_rules_v2_len: fit (2.55, 3.05); pass (0.0, 0.15)
- hybrid_v2: fit (2.45, 3.1); pass (0.0, 0.25)
- pipeline_v2: fit (2.25, 2.65); pass (0.0, 0.0)
- pipeline_critic_v2: fit (2.35, 2.85); pass (0.0, 0.15)
