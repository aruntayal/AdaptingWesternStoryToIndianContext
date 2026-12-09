# Judge ratings (2026-11-12 07:49)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 60.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## dev_tune

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 20 | 2.75 | 3.45 | 0.75 | 0.05 | 0.00 | 5 | 4 | 4 | 0 | 6 | 3 | 4 |
| hybrid | 20 | 2.95 | 3.60 | 0.80 | 0.05 | 0.10 | 5 | 1 | 8 | 0 | 4 | 3 | 4 |
| pipeline_v3 | 20 | 2.65 | 3.40 | 0.80 | 0.00 | 0.10 | 5 | 5 | 8 | 0 | 8 | 2 | 3 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 20 | 2.75 | 3.45 | 0.75 | 0.05 | 0.00 | 5 | 4 | 4 | 0 | 6 | 3 | 4 |
| hybrid | 20 | 2.95 | 3.60 | 0.80 | 0.05 | 0.10 | 5 | 1 | 8 | 0 | 4 | 3 | 4 |
| pipeline_v3 | 20 | 2.65 | 3.40 | 0.80 | 0.00 | 0.10 | 5 | 5 | 8 | 0 | 8 | 2 | 3 |

95% bootstrap intervals over stories:

- few_shot_rules: fit (2.55, 2.95); pass (0.0, 0.0)
- hybrid: fit (2.7, 3.2); pass (0.0, 0.25)
- pipeline_v3: fit (2.35, 2.95); pass (0.0, 0.25)
