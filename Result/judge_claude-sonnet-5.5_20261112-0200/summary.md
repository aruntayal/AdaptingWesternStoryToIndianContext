# Judge ratings (2026-11-12 02:00)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 150.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## test

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 2.85 | 3.85 | 0.75 | 0.00 | 0.20 | 11 | 7 | 7 | 0 | 2 | 1 | 6 |
| few_shot | 20 | 3.15 | 3.95 | 0.55 | 0.05 | 0.35 | 6 | 3 | 6 | 0 | 2 | 1 | 2 |
| few_shot_rules | 20 | 3.20 | 3.85 | 0.60 | 0.05 | 0.30 | 5 | 1 | 7 | 0 | 1 | 1 | 3 |
| pipeline | 20 | 2.40 | 3.05 | 1.00 | 0.05 | 0.00 | 8 | 5 | 9 | 0 | 6 | 12 | 5 |
| pipeline_critic | 20 | 2.45 | 3.05 | 1.00 | 0.00 | 0.00 | 7 | 7 | 7 | 0 | 7 | 14 | 6 |

## dev_heldout

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 10 | 2.70 | 3.80 | 0.80 | 0.10 | 0.20 | 5 | 3 | 5 | 0 | 0 | 1 | 2 |
| few_shot | 10 | 3.10 | 3.60 | 0.50 | 0.20 | 0.40 | 3 | 1 | 4 | 0 | 2 | 0 | 2 |
| few_shot_rules | 10 | 3.30 | 3.70 | 0.60 | 0.00 | 0.30 | 1 | 0 | 5 | 0 | 0 | 1 | 2 |
| pipeline | 10 | 2.70 | 3.20 | 0.70 | 0.10 | 0.10 | 3 | 3 | 4 | 1 | 2 | 2 | 3 |
| pipeline_critic | 10 | 2.80 | 3.20 | 0.90 | 0.10 | 0.10 | 2 | 4 | 6 | 0 | 4 | 3 | 5 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 30 | 2.80 | 3.83 | 0.77 | 0.03 | 0.20 | 16 | 10 | 12 | 0 | 2 | 2 | 8 |
| few_shot | 30 | 3.13 | 3.83 | 0.53 | 0.10 | 0.37 | 9 | 4 | 10 | 0 | 4 | 1 | 4 |
| few_shot_rules | 30 | 3.23 | 3.80 | 0.60 | 0.03 | 0.30 | 6 | 1 | 12 | 0 | 1 | 2 | 5 |
| pipeline | 30 | 2.50 | 3.10 | 0.90 | 0.07 | 0.03 | 11 | 8 | 13 | 1 | 8 | 14 | 8 |
| pipeline_critic | 30 | 2.57 | 3.10 | 0.97 | 0.03 | 0.03 | 9 | 11 | 13 | 0 | 11 | 17 | 11 |

95% bootstrap intervals over stories:

- zero_shot: fit (2.533, 3.067); pass (0.067, 0.367)
- few_shot: fit (2.867, 3.4); pass (0.2, 0.533)
- few_shot_rules: fit (3.0, 3.467); pass (0.133, 0.467)
- pipeline: fit (2.3, 2.7); pass (0.0, 0.1)
- pipeline_critic: fit (2.367, 2.767); pass (0.0, 0.1)
