# Judge analysis
Judgments: Result/judge_gemini_20261112-1659 (100 stories)

## Per system
| system | stories | errors/story | errors/1k words | major share | fit | plot |
|---|---|---|---|---|---|---|
| zero_shot | 20 | 6.75 | 5.72 | 76% | 2.20 | 4.70 |
| few_shot | 20 | 5.95 | 5.47 | 81% | 2.25 | 4.90 |
| few_shot_rules | 20 | 5.75 | 5.17 | 74% | 2.40 | 4.75 |
| pipeline | 20 | 8.20 | 6.52 | 82% | 1.80 | 4.55 |
| pipeline_critic | 20 | 8.00 | 6.08 | 85% | 1.80 | 4.05 |

## Paired sign tests (errors per 1,000 words)
| A | B | A fewer | B fewer | ties | p (sign test) |
|---|---|---|---|---|---|
| zero_shot | few_shot | 10 | 10 | 0 | 1.000 |
| zero_shot | few_shot_rules | 7 | 13 | 0 | 0.263 |
| zero_shot | pipeline | 13 | 7 | 0 | 0.263 |
| zero_shot | pipeline_critic | 11 | 9 | 0 | 0.824 |
| few_shot | few_shot_rules | 8 | 12 | 0 | 0.503 |
| few_shot | pipeline | 12 | 8 | 0 | 0.503 |
| few_shot | pipeline_critic | 11 | 9 | 0 | 0.824 |
| few_shot_rules | pipeline | 17 | 3 | 0 | 0.003 |
| few_shot_rules | pipeline_critic | 14 | 6 | 0 | 0.115 |
| pipeline | pipeline_critic | 11 | 9 | 0 | 0.824 |
