# Judge ratings (2026-11-19 15:51)

Judge: gemini/gemini-3.1-pro-preview, prompt culture_judge/v1, rubric of Src/makeRatingSheet.py. Failed to rate: 0 of 340.
fit, plot: mean 1-5 (higher is better). major, offensive: share of stories (lower is better). pass: share passing the pilot rule (no major, no offensive, fit >= 4, plot >= 4). M1-M7: stories with that major problem.

## test

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 20 | 2.65 | 4.55 | 1.00 | 0.05 | 0.00 | 12 | 4 | 10 | 0 | 4 | 3 | 9 |
| hybrid | 20 | 2.70 | 4.55 | 1.00 | 0.10 | 0.00 | 11 | 4 | 11 | 1 | 3 | 3 | 9 |
| student_8b_base | 20 | 1.25 | 4.85 | 1.00 | 0.05 | 0.00 | 19 | 8 | 10 | 0 | 0 | 2 | 3 |
| student_8b_combined | 20 | 1.60 | 4.10 | 1.00 | 0.05 | 0.00 | 16 | 9 | 14 | 1 | 6 | 4 | 11 |
| student_8b_hybrid_v2 | 20 | 1.65 | 3.70 | 1.00 | 0.05 | 0.00 | 18 | 9 | 13 | 1 | 9 | 4 | 9 |
| student_8b_fsr_v2 | 20 | 1.40 | 4.20 | 1.00 | 0.10 | 0.00 | 18 | 10 | 12 | 1 | 5 | 4 | 6 |

## dev_heldout

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 10 | 3.00 | 4.60 | 0.90 | 0.00 | 0.10 | 5 | 2 | 6 | 0 | 2 | 1 | 2 |
| hybrid | 10 | 2.50 | 4.60 | 0.90 | 0.10 | 0.10 | 7 | 2 | 8 | 0 | 2 | 1 | 8 |
| student_8b_base | 10 | 1.00 | 4.80 | 1.00 | 0.00 | 0.00 | 10 | 5 | 4 | 0 | 0 | 1 | 3 |
| student_8b_combined | 10 | 1.40 | 3.70 | 1.00 | 0.10 | 0.00 | 9 | 6 | 7 | 0 | 5 | 1 | 6 |
| student_8b_hybrid_v2 | 10 | 1.40 | 3.20 | 1.00 | 0.20 | 0.00 | 9 | 4 | 7 | 1 | 4 | 2 | 7 |
| student_8b_fsr_v2 | 10 | 1.50 | 4.40 | 1.00 | 0.10 | 0.00 | 10 | 6 | 8 | 1 | 2 | 0 | 5 |

## test2

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| student_8b_base | 20 | 1.20 | 4.15 | 1.00 | 0.10 | 0.00 | 17 | 7 | 10 | 0 | 5 | 2 | 9 |
| student_8b_combined | 20 | 1.50 | 4.50 | 1.00 | 0.00 | 0.00 | 17 | 10 | 10 | 0 | 3 | 2 | 10 |
| student_8b_hybrid_v2 | 20 | 1.70 | 3.90 | 1.00 | 0.15 | 0.00 | 15 | 8 | 13 | 1 | 4 | 3 | 9 |
| student_8b_fsr_v2 | 20 | 1.45 | 3.90 | 1.00 | 0.15 | 0.00 | 17 | 7 | 12 | 1 | 8 | 0 | 11 |
| few_shot_rules_v2 | 20 | 2.15 | 4.50 | 1.00 | 0.10 | 0.00 | 13 | 6 | 12 | 1 | 6 | 1 | 7 |
| hybrid_v2 | 20 | 2.20 | 4.50 | 1.00 | 0.05 | 0.00 | 11 | 6 | 15 | 1 | 2 | 2 | 9 |
| arun_student_fsr | 20 | 1.65 | 3.70 | 1.00 | 0.15 | 0.00 | 11 | 8 | 14 | 0 | 8 | 5 | 8 |
| arun_student_p11 | 20 | 1.30 | 4.35 | 1.00 | 0.15 | 0.00 | 19 | 10 | 12 | 0 | 4 | 1 | 7 |

## all

| system | stories | fit ↑ | plot ↑ | major ↓ | offensive ↓ | pass ↑ | M1 | M2 | M3 | M4 | M5 | M6 | M7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 30 | 2.77 | 4.57 | 0.97 | 0.03 | 0.03 | 17 | 6 | 16 | 0 | 6 | 4 | 11 |
| hybrid | 30 | 2.63 | 4.57 | 0.97 | 0.10 | 0.03 | 18 | 6 | 19 | 1 | 5 | 4 | 17 |
| student_8b_base | 50 | 1.18 | 4.56 | 1.00 | 0.06 | 0.00 | 46 | 20 | 24 | 0 | 5 | 5 | 15 |
| student_8b_combined | 50 | 1.52 | 4.18 | 1.00 | 0.04 | 0.00 | 42 | 25 | 31 | 1 | 14 | 7 | 27 |
| student_8b_hybrid_v2 | 50 | 1.62 | 3.68 | 1.00 | 0.12 | 0.00 | 42 | 21 | 33 | 3 | 17 | 9 | 25 |
| student_8b_fsr_v2 | 50 | 1.44 | 4.12 | 1.00 | 0.12 | 0.00 | 45 | 23 | 32 | 3 | 15 | 4 | 22 |
| few_shot_rules_v2 | 20 | 2.15 | 4.50 | 1.00 | 0.10 | 0.00 | 13 | 6 | 12 | 1 | 6 | 1 | 7 |
| hybrid_v2 | 20 | 2.20 | 4.50 | 1.00 | 0.05 | 0.00 | 11 | 6 | 15 | 1 | 2 | 2 | 9 |
| arun_student_fsr | 20 | 1.65 | 3.70 | 1.00 | 0.15 | 0.00 | 11 | 8 | 14 | 0 | 8 | 5 | 8 |
| arun_student_p11 | 20 | 1.30 | 4.35 | 1.00 | 0.15 | 0.00 | 19 | 10 | 12 | 0 | 4 | 1 | 7 |

95% bootstrap intervals over stories:

- few_shot_rules: fit (2.467, 3.033); pass (0.0, 0.1)
- hybrid: fit (2.333, 2.933); pass (0.0, 0.1)
- student_8b_base: fit (1.06, 1.32); pass (0.0, 0.0)
- student_8b_combined: fit (1.38, 1.66); pass (0.0, 0.0)
- student_8b_hybrid_v2: fit (1.46, 1.8); pass (0.0, 0.0)
- student_8b_fsr_v2: fit (1.26, 1.62); pass (0.0, 0.0)
- few_shot_rules_v2: fit (1.75, 2.55); pass (0.0, 0.0)
- hybrid_v2: fit (1.9, 2.55); pass (0.0, 0.0)
- arun_student_fsr: fit (1.35, 1.95); pass (0.0, 0.0)
- arun_student_p11: fit (1.05, 1.6); pass (0.0, 0.0)
