# Judge validation on the pilot ratings (2026-11-12 01:48)

Judge: openrouter/openai/gpt-oss-120b, prompt culture_judge/v1. Failed to rate: 0 of 40.

Items: 40 adaptations (gemini, qwen), raters reviewer_1 and reviewer_2.

A judge is as good as a person here when its agreement with each reviewer is close to the reviewers' agreement with each other (first row).

### fit (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.618 | 0.625 | 0.925 | 0.45 |
| judge vs reviewer_1 | 0.155 | 0.95 | 0.8 | 0.275 |
| judge vs reviewer_2 | 0.142 | 0.775 | 0.9 | 0.325 |
| judge vs reviewers' mean | 0.18 | 0.812 | 0.8 | 0.175 |

### plot (1-5)

| pair | Spearman | mean abs diff | within 1 | exact |
|---|---|---|---|---|
| reviewer_1 vs reviewer_2 | 0.535 | 0.35 | 0.95 | 0.7 |
| judge vs reviewer_1 | -0.004 | 0.45 | 0.875 | 0.675 |
| judge vs reviewer_2 | 0.152 | 0.6 | 0.825 | 0.575 |
| judge vs reviewers' mean | 0.095 | 0.525 | 0.85 | 0.5 |

### major (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.875 | 0.593 |
| judge vs reviewer_1 | 0.725 | -0.009 |
| judge vs reviewer_2 | 0.65 | -0.089 |

### offensive (0/1)

| pair | agree | kappa |
|---|---|---|
| reviewer_1 vs reviewer_2 | 0.75 | 0.468 |
| judge vs reviewer_1 | 0.8 | 0.231 |
| judge vs reviewer_2 | 0.65 | 0.239 |

### pass rule (decisions.py: no major, no offensive, fit >= 4, plot >= 4)

Stories passing: reviewers 4/40, judge 0/40; same decision on 36/40.

### problem codes (share of items where the code is ticked)

| code | reviewer_1 | reviewer_2 | judge (major only) |
|---|---|---|---|
| M1 | 0.57 | 0.33 | 0.23 |
| M2 | 0.17 | 0.23 | 0.25 |
| M3 | 0.40 | 0.30 | 0.40 |
| M4 | 0.17 | 0.38 | 0.07 |
| M5 | 0.10 | 0.10 | 0.10 |
| M6 | 0.03 | 0.10 | 0.00 |
| M7 | 0.35 | 0.30 | 0.00 |

### system means

| system | fit (reviewers) | fit (judge) | plot (reviewers) | plot (judge) | major (reviewers) | major (judge) |
|---|---|---|---|---|---|---|
| gemini | 3.62 | 2.75 | 4.85 | 5.00 | 0.65 | 0.80 |
| qwen | 2.60 | 2.75 | 4.20 | 4.75 | 0.97 | 0.85 |
