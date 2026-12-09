# System comparison (2026-11-19 14:58)

Arrows: ↑ higher is better, ↓ lower is better. See the docstring of Src/compareSystems.py for each measure.

Judge not run (--no-llm): plot measures are empty.

## dev_heldout

| system | stories | length_ratio ↑ | repeat_rate ↓ | copy_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 10 | 0.832 | 0.000 | 0.025 | – | – | 0.122 | – | 1.900 | 0.600 | 4.500 | 0.524 | 0.002 | 3 |
| few_shot_rules | 10 | 0.835 | 0.001 | 0.016 | – | – | 0.050 | – | 0.300 | 0.200 | 4.100 | 0.638 | 0.002 | 3 |
| hybrid | 10 | 1.064 | 0.001 | 0.027 | – | – | 0.129 | – | 0.500 | 0.800 | 5.800 | 0.675 | 0.005 | 0 |
| student_8b_base | 10 | 0.984 | 0.001 | 0.866 | – | – | 0.811 | – | 10.000 | 2.000 | 0.700 | 0.417 | – | 0 |
| student_8b_combined | 10 | 0.990 | 0.003 | 0.297 | – | – | 0.225 | – | 2.400 | 0.900 | 3.200 | 0.705 | – | 0 |
| student_8b_hybrid_v2 | 10 | 1.010 | 0.001 | 0.274 | – | – | 0.184 | – | 1.500 | 0.900 | 3.200 | 0.668 | – | 0 |
| student_8b_fsr_v2 | 10 | 0.951 | 0.001 | 0.411 | – | – | 0.308 | – | 4.400 | 1.100 | 2.600 | 0.729 | – | 0 |

## test

| system | stories | length_ratio ↑ | repeat_rate ↓ | copy_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 0.840 | 0.001 | 0.064 | – | – | – | – | 2.700 | 0.600 | 2.700 | 0.759 | – | 8 |
| few_shot_rules | 20 | 0.833 | 0.001 | 0.033 | – | – | – | – | 0.600 | 0.200 | 2.800 | 0.602 | – | 7 |
| hybrid | 20 | 1.066 | 0.000 | 0.045 | – | – | – | – | 1.350 | 0.200 | 4.200 | 0.727 | 0.004 | 0 |
| student_8b_base | 20 | 0.991 | 0.001 | 0.823 | – | – | – | – | 6.800 | 1.150 | 0.750 | 0.530 | – | 0 |
| student_8b_combined | 20 | 0.928 | 0.001 | 0.359 | – | – | – | – | 2.400 | 0.500 | 1.800 | 0.568 | – | 3 |
| student_8b_hybrid_v2 | 20 | 0.983 | 0.001 | 0.204 | – | – | – | – | 2.350 | 0.400 | 2.250 | 0.562 | – | 1 |
| student_8b_fsr_v2 | 20 | 0.932 | 0.001 | 0.490 | – | – | – | – | 5.350 | 0.750 | 2.000 | 0.542 | – | 5 |

## test2

| system | stories | length_ratio ↑ | repeat_rate ↓ | copy_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 0.856 | 0.000 | 0.081 | – | – | – | – | 1.900 | 0.450 | 2.550 | 0.482 | – | 6 |
| student_8b_base | 20 | 1.008 | 0.046 | 0.656 | – | – | – | – | 6.000 | 1.350 | 0.400 | 0.400 | – | 2 |
| student_8b_combined | 20 | 0.936 | 0.001 | 0.403 | – | – | – | – | 3.250 | 0.800 | 1.750 | 0.607 | – | 3 |
| student_8b_hybrid_v2 | 20 | 0.984 | 0.001 | 0.236 | – | – | – | – | 2.650 | 0.850 | 1.850 | 0.761 | – | 0 |
| student_8b_fsr_v2 | 20 | 0.933 | 0.001 | 0.438 | – | – | – | – | 3.700 | 0.850 | 1.450 | 0.451 | – | 6 |
| few_shot_rules_v2 | 20 | 0.849 | 0.000 | 0.086 | – | – | – | – | 1.150 | 0.400 | 2.250 | 0.394 | – | 5 |
| hybrid_v2 | 20 | 1.060 | 0.001 | 0.038 | – | – | – | – | 1.100 | 0.500 | 4.400 | 0.630 | 0.005 | 0 |
| pipeline_v2 | 20 | 1.017 | 0.002 | 0.084 | – | – | – | – | 0.950 | 0.500 | 3.000 | 0.617 | – | 0 |
| arun_student_fsr | 20 | 0.881 | 0.001 | 0.203 | – | – | – | – | 1.450 | 0.550 | 1.850 | 0.536 | – | 5 |
| arun_student_p11 | 20 | 0.970 | 0.001 | 0.559 | – | – | – | – | 3.200 | 0.950 | 1.350 | 0.527 | – | 1 |

## all

| system | stories | length_ratio ↑ | repeat_rate ↓ | copy_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 50 | 0.845 | 0.001 | 0.063 | – | – | 0.122 | – | 2.220 | 0.540 | 3.000 | 0.595 | 0.002 | 17 |
| few_shot_rules | 30 | 0.834 | 0.001 | 0.027 | – | – | 0.050 | – | 0.500 | 0.200 | 3.233 | 0.615 | 0.002 | 10 |
| hybrid | 30 | 1.065 | 0.000 | 0.039 | – | – | 0.129 | – | 1.067 | 0.400 | 4.733 | 0.709 | 0.005 | 0 |
| student_8b_base | 50 | 0.996 | 0.019 | 0.765 | – | – | 0.811 | – | 7.120 | 1.400 | 0.600 | 0.470 | – | 2 |
| student_8b_combined | 50 | 0.944 | 0.001 | 0.364 | – | – | 0.225 | – | 2.740 | 0.700 | 2.060 | 0.612 | – | 6 |
| student_8b_hybrid_v2 | 50 | 0.989 | 0.001 | 0.231 | – | – | 0.184 | – | 2.300 | 0.680 | 2.280 | 0.660 | – | 1 |
| student_8b_fsr_v2 | 50 | 0.936 | 0.001 | 0.453 | – | – | 0.308 | – | 4.500 | 0.860 | 1.900 | 0.554 | – | 11 |
| few_shot_rules_v2 | 20 | 0.849 | 0.000 | 0.086 | – | – | – | – | 1.150 | 0.400 | 2.250 | 0.394 | – | 5 |
| hybrid_v2 | 20 | 1.060 | 0.001 | 0.038 | – | – | – | – | 1.100 | 0.500 | 4.400 | 0.630 | 0.005 | 0 |
| pipeline_v2 | 20 | 1.017 | 0.002 | 0.084 | – | – | – | – | 0.950 | 0.500 | 3.000 | 0.617 | – | 0 |
| arun_student_fsr | 20 | 0.881 | 0.001 | 0.203 | – | – | – | – | 1.450 | 0.550 | 1.850 | 0.536 | – | 5 |
| arun_student_p11 | 20 | 0.970 | 0.001 | 0.559 | – | – | – | – | 3.200 | 0.950 | 1.350 | 0.527 | – | 1 |

95% bootstrap intervals over stories:

- zero_shot: gold_left (0.057, 0.192); length_ratio (0.82, 0.87)
- few_shot_rules: gold_left (0.019, 0.083); length_ratio (0.804, 0.861)
- hybrid: gold_left (0.043, 0.221); length_ratio (1.032, 1.1)
- student_8b_base: gold_left (0.696, 0.904); length_ratio (0.954, 1.05)
- student_8b_combined: gold_left (0.131, 0.329); length_ratio (0.916, 0.969)
- student_8b_hybrid_v2: gold_left (0.09, 0.285); length_ratio (0.968, 1.008)
- student_8b_fsr_v2: gold_left (0.214, 0.411); length_ratio (0.907, 0.963)
- few_shot_rules_v2: length_ratio (0.801, 0.898)
- hybrid_v2: length_ratio (1.021, 1.101)
- pipeline_v2: length_ratio (0.993, 1.043)
- arun_student_fsr: length_ratio (0.833, 0.926)
- arun_student_p11: length_ratio (0.94, 0.996)
