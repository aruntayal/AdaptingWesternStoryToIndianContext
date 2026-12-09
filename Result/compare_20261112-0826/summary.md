# System comparison (2026-11-12 08:26)

Arrows: ↑ higher is better, ↓ lower is better. See the docstring of Src/compareSystems.py for each measure.

## dev_heldout

| system | stories | length_ratio ↑ | repeat_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 10 | 0.832 | 0.000 | 0.959 | 0.010 | 0.122 | 0.088 | 1.900 | 0.600 | 4.500 | 0.524 | 0.002 | 3 |
| zero_shot_rules | 10 | 0.821 | 0.001 | 0.989 | 0.000 | 0.094 | 0.078 | 0.300 | 1.100 | 3.200 | 0.671 | 0.002 | 4 |
| few_shot | 10 | 0.799 | 0.001 | 0.947 | 0.032 | 0.059 | 0.057 | 0.700 | 0.600 | 4.600 | 0.678 | 0.002 | 4 |
| few_shot_rules | 10 | 0.835 | 0.001 | 0.945 | 0.025 | 0.050 | 0.058 | 0.300 | 0.200 | 4.100 | 0.638 | 0.002 | 3 |
| hybrid | 10 | 1.064 | 0.001 | 0.983 | 0.008 | 0.129 | 0.137 | 0.500 | 0.800 | 5.800 | 0.675 | 0.005 | 0 |
| pipeline | 10 | 0.980 | 0.004 | 0.963 | 0.000 | 0.064 | 0.023 | 0.800 | 0.400 | 4.400 | 0.599 | 0.011 | 0 |
| pipeline_critic | 10 | 0.994 | 0.001 | 0.941 | 0.000 | 0.055 | 0.019 | 0.800 | 0.400 | 4.300 | 0.682 | 0.023 | 0 |
| pipeline_v3 | 10 | 1.000 | 0.000 | 0.919 | 0.008 | 0.081 | 0.038 | 0.900 | 0.800 | 5.300 | 0.672 | 0.011 | 0 |
| pipeline_critic_v3 | 10 | 1.028 | 0.000 | 0.930 | 0.018 | 0.105 | 0.034 | 0.600 | 0.800 | 5.200 | 0.829 | 0.024 | 0 |

## test

| system | stories | length_ratio ↑ | repeat_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 20 | 0.840 | 0.001 | 0.967 | 0.000 | – | 0.185 | 2.700 | 0.600 | 2.700 | 0.759 | – | 8 |
| zero_shot_rules | 20 | 0.835 | 0.000 | 0.968 | 0.010 | – | 0.137 | 0.900 | 0.200 | 2.000 | 0.733 | 0.001 | 8 |
| few_shot | 20 | 0.808 | 0.000 | 0.954 | 0.000 | – | 0.056 | 1.200 | 0.400 | 3.500 | 0.680 | – | 10 |
| few_shot_rules | 20 | 0.833 | 0.001 | 0.942 | 0.005 | – | 0.049 | 0.600 | 0.200 | 2.800 | 0.602 | – | 7 |
| hybrid | 20 | 1.066 | 0.000 | 0.936 | 0.005 | – | 0.119 | 1.350 | 0.200 | 4.200 | 0.727 | 0.004 | 0 |
| pipeline | 20 | 0.957 | 0.005 | 0.953 | 0.013 | – | 0.070 | 1.300 | 0.400 | 4.200 | 0.649 | – | 0 |
| pipeline_critic | 20 | 0.985 | 0.007 | 0.925 | 0.012 | – | 0.078 | 1.050 | 0.400 | 5.000 | 0.679 | – | 0 |
| pipeline_v3 | 20 | 0.994 | 0.000 | 0.922 | 0.017 | – | 0.109 | 1.200 | 0.400 | 4.650 | 0.746 | 0.009 | 0 |
| pipeline_critic_v3 | 20 | 1.028 | 0.000 | 0.925 | 0.009 | – | 0.081 | 0.800 | 0.450 | 4.850 | 0.681 | 0.020 | 0 |

## all

| system | stories | length_ratio ↑ | repeat_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zero_shot | 30 | 0.837 | 0.001 | 0.964 | 0.003 | 0.122 | 0.153 | 2.433 | 0.600 | 3.300 | 0.669 | 0.002 | 11 |
| zero_shot_rules | 30 | 0.830 | 0.000 | 0.975 | 0.007 | 0.094 | 0.118 | 0.700 | 0.500 | 2.400 | 0.709 | 0.002 | 12 |
| few_shot | 30 | 0.805 | 0.000 | 0.951 | 0.011 | 0.059 | 0.056 | 1.033 | 0.467 | 3.867 | 0.680 | 0.002 | 14 |
| few_shot_rules | 30 | 0.834 | 0.001 | 0.943 | 0.012 | 0.050 | 0.052 | 0.500 | 0.200 | 3.233 | 0.615 | 0.002 | 10 |
| hybrid | 30 | 1.065 | 0.000 | 0.951 | 0.006 | 0.129 | 0.125 | 1.067 | 0.400 | 4.733 | 0.709 | 0.005 | 0 |
| pipeline | 30 | 0.964 | 0.004 | 0.957 | 0.008 | 0.064 | 0.054 | 1.133 | 0.400 | 4.267 | 0.632 | 0.011 | 0 |
| pipeline_critic | 30 | 0.988 | 0.005 | 0.930 | 0.008 | 0.055 | 0.058 | 0.967 | 0.400 | 4.767 | 0.680 | 0.023 | 0 |
| pipeline_v3 | 30 | 0.996 | 0.000 | 0.921 | 0.014 | 0.081 | 0.085 | 1.100 | 0.533 | 4.867 | 0.721 | 0.010 | 0 |
| pipeline_critic_v3 | 30 | 1.028 | 0.000 | 0.926 | 0.012 | 0.105 | 0.065 | 0.733 | 0.567 | 4.967 | 0.727 | 0.021 | 0 |

95% bootstrap intervals over stories:

- zero_shot: plot_kept (0.94, 0.986); gold_left (0.057, 0.192); silver_left (0.089, 0.232); length_ratio (0.81, 0.864)
- zero_shot_rules: plot_kept (0.951, 0.994); gold_left (0.039, 0.16); silver_left (0.056, 0.196); length_ratio (0.8, 0.862)
- few_shot: plot_kept (0.924, 0.976); gold_left (0.027, 0.095); silver_left (0.031, 0.088); length_ratio (0.773, 0.837)
- few_shot_rules: plot_kept (0.907, 0.972); gold_left (0.019, 0.083); silver_left (0.028, 0.083); length_ratio (0.804, 0.861)
- hybrid: plot_kept (0.918, 0.979); gold_left (0.043, 0.221); silver_left (0.072, 0.183); length_ratio (1.032, 1.1)
- pipeline: plot_kept (0.928, 0.981); gold_left (0.03, 0.102); silver_left (0.021, 0.097); length_ratio (0.948, 0.98)
- pipeline_critic: plot_kept (0.888, 0.966); gold_left (0.023, 0.096); silver_left (0.023, 0.103); length_ratio (0.965, 1.013)
- pipeline_v3: plot_kept (0.883, 0.954); gold_left (0.037, 0.126); silver_left (0.034, 0.162); length_ratio (0.977, 1.014)
- pipeline_critic_v3: plot_kept (0.888, 0.96); gold_left (0.051, 0.166); silver_left (0.03, 0.107); length_ratio (1.006, 1.048)
