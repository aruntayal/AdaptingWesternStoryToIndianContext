# Judge ratings (2026-11-12 02:32)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 40.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## dev_tune

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pipeline | 20 | 2.50 | 2.95 | 0.90 | 0.10 | 0.05 | 8 | 6 | 9 | 0 | 8 | 10 | 3 |
| pipeline_v3 | 20 | 2.65 | 3.40 | 0.80 | 0.00 | 0.10 | 5 | 5 | 8 | 0 | 8 | 2 | 3 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| pipeline | 20 | 2.50 | 2.95 | 0.90 | 0.10 | 0.05 | 8 | 6 | 9 | 0 | 8 | 10 | 3 |
| pipeline_v3 | 20 | 2.65 | 3.40 | 0.80 | 0.00 | 0.10 | 5 | 5 | 8 | 0 | 8 | 2 | 3 |

95% bootstrap intervals over stories:

- pipeline: fit (2.25, 2.75); pass (0.0, 0.15)
- pipeline_v3: fit (2.35, 2.95); pass (0.0, 0.25)
