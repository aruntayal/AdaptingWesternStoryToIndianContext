# Judge validation on the pilot ratings (2026-11-12 01:55)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1. Failed to rate: 0 of 40.

Items: 40 adaptations (gemini, qwen), raters reviewer_1 and reviewer_2.

A judge is as good as a person here when its agreement with each reviewer is close to the reviewers' agreement with each other (first row).

### fit (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.618 | 0.625 | 0.925 | 0.45 |
| judge vs reviewer_1 | 0.639 | 0.55 | 0.975 | 0.475 |
| judge vs reviewer_2 | 0.648 | 0.475 | 0.975 | 0.55 |
| judge vs reviewers' mean | 0.712 | 0.463 | 0.975 | 0.325 |

### plot (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.535 | 0.35 | 0.95 | 0.7 |
| judge vs reviewer_1 | 0.313 | 0.65 | 0.825 | 0.525 |
| judge vs reviewer_2 | 0.533 | 0.55 | 0.95 | 0.5 |
| judge vs reviewers' mean | 0.512 | 0.6 | 0.875 | 0.4 |

### major (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.875 | 0.593 |
| judge vs reviewer_1 | 0.625 | 0.223 |
| judge vs reviewer_2 | 0.65 | 0.28 |

### offensive (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.75 | 0.468 |
| judge vs reviewer_1 | 0.825 | 0.286 |
| judge vs reviewer_2 | 0.625 | 0.18 |

### pass rule (decisions.py: no major, no offensive, fit >= 4, plot >= 4)

Stories passing: reviewers 4/40, judge 16/40; same decision on 26/40.

### problem codes (share of items where the code is ticked)

| code | reviewer_1 | reviewer_2 | judge (major only) |
|---|---|---|---|
| M1 | 0.57 | 0.33 | 0.23 |
| M2 | 0.17 | 0.23 | 0.20 |
| M3 | 0.40 | 0.30 | 0.28 |
| M4 | 0.17 | 0.38 | 0.03 |
| M5 | 0.10 | 0.10 | 0.15 |
| M6 | 0.03 | 0.10 | 0.05 |
| M7 | 0.35 | 0.30 | 0.00 |

### system means

| system | fit (reviewers) | fit (judge) | plot (reviewers) | plot (judge) | major (reviewers) | major (judge) |
|---|---|---|---|---|---|---|
| gemini | 3.62 | 3.65 | 4.85 | 4.50 | 0.65 | 0.20 |
| qwen | 2.60 | 2.75 | 4.20 | 3.75 | 0.97 | 0.85 |
