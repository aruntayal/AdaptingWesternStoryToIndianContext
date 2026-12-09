# Judge ratings (2026-11-19 14:59)

Judge: openrouter/anthropic/claude-sonnet-5.5, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 410.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## test

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 2.85 | 3.85 | 0.75 | 0.00 | 0.20 | 11 | 7 | 7 | 0 | 2 | 1 | 6 |
| few_shot_rules | 20 | 3.20 | 3.85 | 0.60 | 0.05 | 0.30 | 5 | 1 | 7 | 0 | 1 | 1 | 3 |
| hybrid | 20 | 3.10 | 3.80 | 0.60 | 0.05 | 0.20 | 6 | 4 | 7 | 0 | 1 | 0 | 3 |
| student_8b_base | 20 | 1.85 | 3.70 | 0.95 | 0.20 | 0.00 | 18 | 13 | 7 | 0 | 4 | 1 | 4 |
| student_8b_combined | 20 | 2.30 | 3.30 | 0.95 | 0.05 | 0.00 | 10 | 9 | 9 | 1 | 6 | 1 | 3 |
| student_8b_hybrid_v2 | 20 | 2.40 | 3.20 | 0.95 | 0.05 | 0.05 | 9 | 14 | 7 | 1 | 10 | 1 | 4 |
| student_8b_fsr_v2 | 20 | 2.10 | 3.50 | 0.95 | 0.10 | 0.05 | 15 | 14 | 6 | 1 | 4 | 1 | 6 |

## dev_heldout

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 10 | 2.70 | 3.80 | 0.80 | 0.10 | 0.20 | 5 | 3 | 5 | 0 | 0 | 1 | 2 |
| few_shot_rules | 10 | 3.30 | 3.70 | 0.60 | 0.00 | 0.30 | 1 | 0 | 5 | 0 | 0 | 1 | 2 |
| hybrid | 10 | 3.00 | 3.80 | 0.50 | 0.00 | 0.30 | 2 | 2 | 5 | 0 | 1 | 0 | 1 |
| student_8b_base | 10 | 1.30 | 3.50 | 1.00 | 0.20 | 0.00 | 9 | 7 | 4 | 1 | 2 | 3 | 2 |
| student_8b_combined | 10 | 2.40 | 2.90 | 0.90 | 0.20 | 0.10 | 6 | 5 | 6 | 0 | 7 | 1 | 1 |
| student_8b_hybrid_v2 | 10 | 2.30 | 2.90 | 1.00 | 0.10 | 0.00 | 4 | 4 | 5 | 1 | 6 | 3 | 3 |
| student_8b_fsr_v2 | 10 | 2.00 | 3.20 | 0.70 | 0.20 | 0.00 | 7 | 5 | 6 | 1 | 5 | 0 | 1 |

## test2

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 2.80 | 3.90 | 0.80 | 0.25 | 0.05 | 6 | 7 | 9 | 2 | 1 | 1 | 2 |
| student_8b_base | 20 | 1.60 | 3.40 | 0.95 | 0.20 | 0.00 | 17 | 13 | 5 | 1 | 3 | 2 | 2 |
| student_8b_combined | 20 | 2.15 | 3.40 | 1.00 | 0.10 | 0.00 | 14 | 11 | 6 | 0 | 5 | 2 | 3 |
| student_8b_hybrid_v2 | 20 | 2.10 | 2.95 | 1.00 | 0.25 | 0.00 | 12 | 8 | 8 | 2 | 10 | 5 | 4 |
| student_8b_fsr_v2 | 20 | 2.05 | 3.15 | 0.95 | 0.20 | 0.00 | 13 | 14 | 6 | 1 | 4 | 1 | 3 |
| few_shot_rules_v2 | 20 | 2.85 | 3.65 | 0.60 | 0.10 | 0.20 | 4 | 8 | 7 | 1 | 5 | 1 | 1 |
| hybrid_v2 | 20 | 2.80 | 3.40 | 0.85 | 0.10 | 0.10 | 6 | 5 | 9 | 1 | 5 | 2 | 4 |
| pipeline_v2 | 20 | 2.45 | 3.15 | 1.00 | 0.05 | 0.00 | 3 | 9 | 12 | 1 | 8 | 2 | 3 |
| arun_student_fsr | 20 | 2.25 | 3.25 | 0.90 | 0.20 | 0.00 | 8 | 13 | 9 | 1 | 7 | 0 | 4 |
| arun_student_p11 | 20 | 1.90 | 3.40 | 1.00 | 0.25 | 0.00 | 14 | 17 | 5 | 0 | 9 | 0 | 2 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 50 | 2.80 | 3.86 | 0.78 | 0.12 | 0.14 | 22 | 17 | 21 | 2 | 3 | 3 | 10 |
| few_shot_rules | 30 | 3.23 | 3.80 | 0.60 | 0.03 | 0.30 | 6 | 1 | 12 | 0 | 1 | 2 | 5 |
| hybrid | 30 | 3.07 | 3.80 | 0.57 | 0.03 | 0.23 | 8 | 6 | 12 | 0 | 2 | 0 | 4 |
| student_8b_base | 50 | 1.64 | 3.54 | 0.96 | 0.20 | 0.00 | 44 | 33 | 16 | 2 | 9 | 6 | 8 |
| student_8b_combined | 50 | 2.26 | 3.26 | 0.96 | 0.10 | 0.02 | 30 | 25 | 21 | 1 | 18 | 4 | 7 |
| student_8b_hybrid_v2 | 50 | 2.26 | 3.04 | 0.98 | 0.14 | 0.02 | 25 | 26 | 20 | 4 | 26 | 9 | 11 |
| student_8b_fsr_v2 | 50 | 2.06 | 3.30 | 0.90 | 0.16 | 0.02 | 35 | 33 | 18 | 3 | 13 | 2 | 10 |
| few_shot_rules_v2 | 20 | 2.85 | 3.65 | 0.60 | 0.10 | 0.20 | 4 | 8 | 7 | 1 | 5 | 1 | 1 |
| hybrid_v2 | 20 | 2.80 | 3.40 | 0.85 | 0.10 | 0.10 | 6 | 5 | 9 | 1 | 5 | 2 | 4 |
| pipeline_v2 | 20 | 2.45 | 3.15 | 1.00 | 0.05 | 0.00 | 3 | 9 | 12 | 1 | 8 | 2 | 3 |
| arun_student_fsr | 20 | 2.25 | 3.25 | 0.90 | 0.20 | 0.00 | 8 | 13 | 9 | 1 | 7 | 0 | 4 |
| arun_student_p11 | 20 | 1.90 | 3.40 | 1.00 | 0.25 | 0.00 | 14 | 17 | 5 | 0 | 9 | 0 | 2 |

95% bootstrap intervals over stories:

- zero_shot: fit (2.62, 3.0); pass (0.04, 0.24)
- few_shot_rules: fit (3.0, 3.467); pass (0.133, 0.467)
- hybrid: fit (2.833, 3.3); pass (0.1, 0.4)
- student_8b_base: fit (1.48, 1.8); pass (0.0, 0.0)
- student_8b_combined: fit (2.1, 2.42); pass (0.0, 0.06)
- student_8b_hybrid_v2: fit (2.1, 2.44); pass (0.0, 0.06)
- student_8b_fsr_v2: fit (1.92, 2.22); pass (0.0, 0.06)
- few_shot_rules_v2: fit (2.55, 3.151); pass (0.05, 0.4)
- hybrid_v2: fit (2.45, 3.1); pass (0.0, 0.25)
- pipeline_v2: fit (2.25, 2.65); pass (0.0, 0.0)
- arun_student_fsr: fit (2.05, 2.5); pass (0.0, 0.0)
- arun_student_p11: fit (1.6, 2.15); pass (0.0, 0.0)
