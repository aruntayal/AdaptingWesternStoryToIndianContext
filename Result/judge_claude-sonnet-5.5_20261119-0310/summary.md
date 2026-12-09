# Judge ratings (2026-11-19 03:10)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 396.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## train

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules_v2 | 198 | 3.10 | 3.93 | 0.64 | 0.09 | 0.22 | 38 | 26 | 73 | 6 | 27 | 7 | 25 |
| hybrid_v2 | 198 | 3.17 | 3.79 | 0.61 | 0.07 | 0.25 | 38 | 35 | 60 | 3 | 20 | 10 | 25 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules_v2 | 198 | 3.10 | 3.93 | 0.64 | 0.09 | 0.22 | 38 | 26 | 73 | 6 | 27 | 7 | 25 |
| hybrid_v2 | 198 | 3.17 | 3.79 | 0.61 | 0.07 | 0.25 | 38 | 35 | 60 | 3 | 20 | 10 | 25 |

95% bootstrap intervals over stories:

- few_shot_rules_v2: fit (3.005, 3.182); pass (0.162, 0.273)
- hybrid_v2: fit (3.081, 3.258); pass (0.192, 0.313)
