# System comparison (2026-11-12 07:48)

Arrows: ↑ higher is better, ↓ lower is better. See the docstring of Src/compareSystems.py for each measure.

Judge not run (--no-llm): plot measures are empty.

## dev_tune

| system | stories | length_ratio ↑ | repeat_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 20 | 0.850 | 0.020 | – | – | 0.064 | – | 0.700 | 0.450 | 3.200 | 0.711 | 0.002 | 6 |
| hybrid | 20 | 1.075 | 0.018 | – | – | 0.158 | – | 0.900 | 0.300 | 3.750 | 0.652 | 0.005 | 0 |
| pipeline_v3 | 20 | 1.005 | 0.011 | – | – | 0.115 | – | 1.100 | 0.300 | 3.800 | 0.755 | 0.009 | 0 |

## all

| system | stories | length_ratio ↑ | repeat_rate ↓ | plot_kept ↑ | plot_missing ↓ | gold_left ↓ | silver_left ↓ | names_left ↓ | western_markers ↓ | kb_items ↑ | hindi_belt ↑ | cost_usd ↓ | shortened |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| few_shot_rules | 20 | 0.850 | 0.020 | – | – | 0.064 | – | 0.700 | 0.450 | 3.200 | 0.711 | 0.002 | 6 |
| hybrid | 20 | 1.075 | 0.018 | – | – | 0.158 | – | 0.900 | 0.300 | 3.750 | 0.652 | 0.005 | 0 |
| pipeline_v3 | 20 | 1.005 | 0.011 | – | – | 0.115 | – | 1.100 | 0.300 | 3.800 | 0.755 | 0.009 | 0 |

95% bootstrap intervals over stories:

- few_shot_rules: gold_left (0.031, 0.101); length_ratio (0.813, 0.889)
- hybrid: gold_left (0.092, 0.235); length_ratio (1.027, 1.123)
- pipeline_v3: gold_left (0.052, 0.19); length_ratio (0.978, 1.034)
