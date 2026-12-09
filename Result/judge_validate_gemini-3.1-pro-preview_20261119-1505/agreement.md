# Judge validation on the pilot ratings (2026-11-19 15:05)

Judge: gemini/gemini-3.1-pro-preview, prompt culture_judge/v1. Failed to rate: 0 of 40.

Items: 40 adaptations (gemini, qwen), raters reviewer_1 and reviewer_2.

A judge is as good as a person here when its agreement with each reviewer is close to the reviewers' agreement with each other (first row).

### fit (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.618 | 0.625 | 0.925 | 0.45 |
| judge vs reviewer_1 | 0.616 | 0.825 | 0.875 | 0.3 |
| judge vs reviewer_2 | 0.616 | 0.6 | 0.9 | 0.5 |
| judge vs reviewers' mean | 0.675 | 0.662 | 0.825 | 0.275 |

### plot (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.535 | 0.35 | 0.95 | 0.7 |
| judge vs reviewer_1 | 0.104 | 0.55 | 0.85 | 0.6 |
| judge vs reviewer_2 | 0.54 | 0.4 | 0.925 | 0.675 |
| judge vs reviewers' mean | 0.44 | 0.475 | 0.875 | 0.525 |

### major (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.875 | 0.593 |
| judge vs reviewer_1 | 0.825 | 0.136 |
| judge vs reviewer_2 | 0.75 | 0.061 |

### offensive (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.75 | 0.468 |
| judge vs reviewer_1 | 0.825 | 0.186 |
| judge vs reviewer_2 | 0.575 | 0.061 |

### pass rule (decisions.py: no major, no offensive, fit >= 4, plot >= 4)

Stories passing: reviewers 4/40, judge 3/40; same decision on 35/40.

### problem codes (share of items where the code is ticked)

| code | reviewer_1 | reviewer_2 | judge (major only) |
|---|---|---|---|
| M1 | 0.57 | 0.33 | 0.60 |
| M2 | 0.17 | 0.23 | 0.33 |
| M3 | 0.40 | 0.30 | 0.65 |
| M4 | 0.17 | 0.38 | 0.00 |
| M5 | 0.10 | 0.10 | 0.05 |
| M6 | 0.03 | 0.10 | 0.05 |
| M7 | 0.35 | 0.30 | 0.17 |

### system means

| system | fit (reviewers) | fit (judge) | plot (reviewers) | plot (judge) | major (reviewers) | major (judge) |
|---|---|---|---|---|---|---|
| gemini | 3.62 | 3.35 | 4.85 | 5.00 | 0.65 | 0.85 |
| qwen | 2.60 | 2.10 | 4.20 | 4.25 | 0.97 | 1.00 |
