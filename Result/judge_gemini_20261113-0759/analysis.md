# Judge analysis
Judgments: Result/judge_gemini_20261113-0759 (140 stories)

## Per system
| system | stories | errors/story | errors/1k words | major share | fit | plot |
|---|---|---|---|---|---|---|
| zero_shot | 20 | 5.55 | 5.17 | 81% | 2.00 | 4.80 |
| few_shot | 20 | 6.55 | 6.29 | 80% | 2.05 | 4.80 |
| few_shot_rules | 20 | 5.75 | 5.65 | 77% | 2.15 | 4.80 |
| few_shot_rules_v2 | 20 | 5.85 | 5.70 | 80% | 2.10 | 4.70 |
| pipeline | 20 | 8.90 | 7.43 | 84% | 1.75 | 4.70 |
| pipeline_v2 | 20 | 7.20 | 5.76 | 83% | 1.80 | 4.75 |
| pipeline_critic_v2 | 20 | 7.65 | 5.92 | 88% | 1.80 | 4.55 |

## Paired sign tests (errors per 1,000 words)
| A | B | A fewer | B fewer | ties | p (sign test) |
|---|---|---|---|---|---|
| zero_shot | few_shot | 14 | 6 | 0 | 0.115 |
| zero_shot | few_shot_rules | 9 | 11 | 0 | 0.824 |
| zero_shot | few_shot_rules_v2 | 10 | 10 | 0 | 1.000 |
| zero_shot | pipeline | 17 | 3 | 0 | 0.003 |
| zero_shot | pipeline_v2 | 11 | 9 | 0 | 0.824 |
| zero_shot | pipeline_critic_v2 | 13 | 7 | 0 | 0.263 |
| few_shot | few_shot_rules | 8 | 12 | 0 | 0.503 |
| few_shot | few_shot_rules_v2 | 9 | 11 | 0 | 0.824 |
| few_shot | pipeline | 15 | 5 | 0 | 0.041 |
| few_shot | pipeline_v2 | 8 | 12 | 0 | 0.503 |
| few_shot | pipeline_critic_v2 | 7 | 13 | 0 | 0.263 |
| few_shot_rules | few_shot_rules_v2 | 10 | 10 | 0 | 1.000 |
| few_shot_rules | pipeline | 15 | 5 | 0 | 0.041 |
| few_shot_rules | pipeline_v2 | 10 | 10 | 0 | 1.000 |
| few_shot_rules | pipeline_critic_v2 | 11 | 9 | 0 | 0.824 |
| few_shot_rules_v2 | pipeline | 14 | 6 | 0 | 0.115 |
| few_shot_rules_v2 | pipeline_v2 | 12 | 8 | 0 | 0.503 |
| few_shot_rules_v2 | pipeline_critic_v2 | 12 | 8 | 0 | 0.503 |
| pipeline | pipeline_v2 | 7 | 13 | 0 | 0.263 |
| pipeline | pipeline_critic_v2 | 6 | 14 | 0 | 0.115 |
| pipeline_v2 | pipeline_critic_v2 | 8 | 7 | 5 | 1.000 |

## Stability (Result/judge_gemini-seed1_20261114-0011)
Stories judged twice: 21
- error count: mean 5.71 vs 5.67; mean absolute difference 0.90; correlation 0.76
- fit: same score in 17/21, within 1 in 21/21
- plot: same score in 19/21

| system | stories | errors/1k first | errors/1k again |
|---|---|---|---|
| zero_shot | 3 | 5.58 | 6.00 |
| few_shot | 3 | 6.52 | 6.23 |
| few_shot_rules | 3 | 6.23 | 6.17 |
| few_shot_rules_v2 | 3 | 5.45 | 5.12 |
| pipeline | 3 | 7.66 | 7.05 |
| pipeline_v2 | 3 | 4.37 | 4.50 |
| pipeline_critic_v2 | 3 | 5.34 | 5.85 |

Order (fewest errors first), first: pipeline_v2, pipeline_critic_v2, few_shot_rules_v2, zero_shot, few_shot_rules, few_shot, pipeline
Order, again: pipeline_v2, few_shot_rules_v2, pipeline_critic_v2, zero_shot, few_shot_rules, few_shot, pipeline

## Precision (Data/Ratings/judge_check_20261113.xlsx)
| system | marked | real | not an error | unsure | precision (real / marked real or not) |
|---|---|---|---|---|---|
| pipeline | 3 | 2 | 0 | 1 | 100% |
| ALL | 27 | 19 | 3 | 5 | 86% |
| pipeline_v2 | 4 | 3 | 0 | 1 | 100% |
| few_shot | 4 | 2 | 1 | 1 | 67% |
| zero_shot | 4 | 3 | 0 | 1 | 100% |
| pipeline_critic_v2 | 4 | 4 | 0 | 0 | 100% |
| few_shot_rules | 4 | 3 | 0 | 1 | 100% |
| few_shot_rules_v2 | 4 | 2 | 2 | 0 | 50% |
