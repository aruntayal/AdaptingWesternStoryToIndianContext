# Result index

Every folder in `Result/`, grouped. **★ = final run used in the reports**; the others are earlier or superseded runs, kept
for the record (prune as you like). Each adaptation folder has `results.jsonl` (one adapted story per line, with title,
text, metrics and for pipelines the full trace) and `summary.json`; judge folders have `per_story.csv` and `summary.md`.

## 1. Adaptations: 235B systems (Test, Dev held-out, Test 2)

| | folder | what |
|---|---|---|
| ★ | `few_shot_qwen_dev_heldout_20261111-1610` | few_shot, dev_heldout |
| ★ | `few_shot_qwen_test2_20261112-1852` | few_shot, test2 |
| ★ | `few_shot_qwen_test_20261104-1241` | few_shot, test |
| ★ | `few_shot_rules_qwen_dev_heldout_20261111-1618` | few_shot_rules, dev_heldout |
| ★ | `few_shot_rules_qwen_test2_20261112-1852` | few_shot_rules (rules v1), test2 |
| ★ | `few_shot_rules_qwen_test_20261104-1301` | few_shot_rules, test |
| ★ | `few_shot_rules_v2_len_qwen_test2_20261113-1523` | few_shot_rules_v2 + length (team), test2 |
| ★ | `few_shot_rules_v2_qwen_test2_20261112-2041` | few_shot_rules_v2, test2 |
| ★ | `hybrid_qwen_dev_heldout_20261112-0821` | hybrid, dev_heldout |
| ★ | `hybrid_qwen_test_20261112-0808` | hybrid, test |
| ★ | `hybrid_v2_qwen_test2_20261118-0932` | hybrid_v2, test2 |
|  | `pairwise_gemini_20261115-1941` |  |
| ★ | `pipeline_critic_qwen_dev_heldout_20261111-0854` | pipeline_critic, dev_heldout |
| ★ | `pipeline_critic_qwen_test_20261104-1440` | pipeline_critic, test |
| ★ | `pipeline_critic_qwen_w3_dev_heldout_20261112-0437` | pipeline_critic_fix, dev_heldout |
| ★ | `pipeline_critic_qwen_w3_test_20261112-0402` | pipeline_critic_fix, test |
| ★ | `pipeline_critic_v2_qwen_test2_20261112-2349` | pipeline_critic_v2 (team), test2 |
| ★ | `pipeline_onepass_qwen_test2_20261113-1840` | pipeline_onepass (team), test2 |
| ★ | `pipeline_qwen_dev_heldout_20261111-0817` | pipeline, dev_heldout |
|  | `pipeline_qwen_test-repeat_20261104-1435` |  |
| ★ | `pipeline_qwen_test2_20261112-2320` | pipeline (frozen), test2 |
| ★ | `pipeline_qwen_test_20261104-1434` | pipeline, test |
| ★ | `pipeline_qwen_w3_dev_heldout_20261112-0411` | pipeline_fix, dev_heldout |
| ★ | `pipeline_qwen_w3_test_20261112-0322` | pipeline_fix, test |
| ★ | `pipeline_v2_qwen_test2_20261112-2324` | pipeline_v2 = P1.1 (team), test2 |
| ★ | `zero_shot_qwen_dev_heldout_20261111-1602` | zero_shot, dev_heldout |
| ★ | `zero_shot_qwen_test2_20261112-1805` | zero_shot, test2 |
| ★ | `zero_shot_qwen_test_20261104-1218` | zero_shot, test |
| ★ | `zero_shot_rules_qwen_dev_heldout_20261112-0802` | zero_shot_rules, dev_heldout |
| ★ | `zero_shot_rules_qwen_test_20261112-0754` | zero_shot_rules, test |

## 2. Adaptations: pilot

| | folder | what |
|---|---|---|
|  | `b0_checks.csv` |  |
|  | `b0_flags.csv` |  |
| ★ | `b0_pilot_gemini_20261008-2025` | zero_shot Gemini 3.1 Pro, pilot (human-rated) |
| ★ | `b0_pilot_qwen_20261008-0307` | zero_shot Qwen, pilot (human-rated) |
|  | `b0_trace.csv` |  |
|  | `b1_checks.csv` |  |
| ★ | `b1_pilot_qwen_b1_20261012-1946` | few_shot Qwen, pilot |
| ★ | `pipeline_critic_qwen_pilot_20261111-0541` | pipeline_critic, pilot |
| ★ | `pipeline_qwen_pilot_20261111-0404` | pipeline, pilot |

## 3. Distillation: teacher outputs (training data)

| | folder | what |
|---|---|---|
| ★ | `few_shot_rules_v2_teacher_train_20261118-1730` | TEACHER few_shot_rules_v2 on 198 training stories |
| ★ | `hybrid_v2_teacher_train_20261118-1749` | TEACHER hybrid_v2 on 198 training stories |

## 3b. Distillation: team teacher outputs (training data)

| | folder | what |
|---|---|---|
| ★ | `few_shot_rules_v2_qwen_student-part1of3_20261113-2135` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |
| ★ | `few_shot_rules_v2_qwen_student-part2of3_20261113-2137` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |
| ★ | `few_shot_rules_v2_qwen_student-part3of3_20261113-2139` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |
| ★ | `pipeline_v2_qwen_student-part1of3_20261114-0037` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |
| ★ | `pipeline_v2_qwen_student-part2of3_20261114-0030` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |
| ★ | `pipeline_v2_qwen_student-part3of3_20261114-0038` | team TEACHER outputs on the team's student set (training data for its fsr / P1.1 students) |

## 4. Distillation: our students (Qwen3-8B)

| | folder | what |
|---|---|---|
|  | `student_qwen3_8b_base_dev_heldout_20261119-0727` |  |
|  | `student_qwen3_8b_base_test2_20261119-0727` |  |
|  | `student_qwen3_8b_base_test_20261119-0727` |  |
|  | `student_qwen3_8b_combined_dev_heldout_20261119-0727` |  |
|  | `student_qwen3_8b_combined_test2_20261119-0727` |  |
|  | `student_qwen3_8b_combined_test_20261119-0727` |  |
|  | `student_qwen3_8b_fsr2_dev_heldout_20261119-1457` |  |
|  | `student_qwen3_8b_fsr2_test2_20261119-1457` |  |
|  | `student_qwen3_8b_fsr2_test_20261119-1457` |  |
|  | `student_qwen3_8b_hybrid2_dev_heldout_20261119-1314` |  |
|  | `student_qwen3_8b_hybrid2_test2_20261119-1314` |  |
|  | `student_qwen3_8b_hybrid2_test_20261119-1314` |  |

## 5. Distillation: team students (Qwen3-8B)

| | folder | what |
|---|---|---|
|  | `qwen8b_few_shot_rules_v2_qwen3-8b_test2_20261116-0642` |  |
|  | `qwen8b_few_shot_rules_v2_qwen3-8b_test_20261116-0642` |  |
|  | `student_base_qwen3-8b_test2_20261116-0443` |  |
|  | `student_base_qwen3-8b_test_20261116-0443` |  |
|  | `student_fsr_e5r32_qwen3-8b_test2_20261116-1501` |  |
|  | `student_p11_e5r32_qwen3-8b_test2_20261116-0957` |  |
|  | `student_p11_qwen3-8b_test2_20261115-1621` |  |
|  | `student_p11_qwen3-8b_test_20261115-1621` |  |

## 6. Judges: validation against human ratings

| | folder | what |
|---|---|---|
| ★ | `judge_validate_claude-sonnet-5.5_20261112-0155` | Sonnet vs human pilot ratings (validation) |
| ★ | `judge_validate_gemini-3.1-pro-preview_20261119-1505` | Gemini vs human pilot ratings (validation) |
| ★ | `judge_validate_gpt-oss-120b_20261112-0148` | gpt-oss validation (failed: rejected judge) |
| ★ | `judge_validate_pairs_claude-sonnet-5.5_20261112-0156` | Sonnet pairwise validation |
| ★ | `judge_validate_pairs_gpt-oss-120b_20261112-0152` | gpt-oss pairwise (failed) |

## 7. Judges: scoring runs

| | folder | what |
|---|---|---|
|  | `judge_claude-sonnet-5.5_20261112-0200` |  |
|  | `judge_claude-sonnet-5.5_20261112-0232` |  |
|  | `judge_claude-sonnet-5.5_20261112-0444` |  |
|  | `judge_claude-sonnet-5.5_20261112-0749` |  |
| ★ | `judge_claude-sonnet-5.5_20261112-0827` | Sonnet judge: 9 systems x 30 fair stories (main comparison) |
| ★ | `judge_claude-sonnet-5.5_20261118-0941` | Sonnet judge: 6 systems x Test 2 |
| ★ | `judge_claude-sonnet-5.5_20261119-0310` | Sonnet judge: 396 teacher outputs (training-data filter) |
|  | `judge_claude-sonnet-5.5_20261119-0732` |  |
|  | `judge_claude-sonnet-5.5_20261119-1316` |  |
| ★ | `judge_claude-sonnet-5.5_20261119-1459` | Sonnet judge: students + teachers (distillation) |
| ★ | `judge_gemini-3.1-pro-preview_20261119-1551` | Gemini judge (our rubric): students + teachers |
|  | `judge_gemini-seed1_20261113-2357` |  |
|  | `judge_gemini-seed1_20261114-0011` |  |
|  | `judge_gemini_20261112-1543` |  |
|  | `judge_gemini_20261112-1555` |  |
|  | `judge_gemini_20261112-1659` |  |
|  | `judge_gemini_20261113-0055` |  |
| ★ | `judge_gemini_20261113-0759` | team TALES judge (Gemini): systems |
|  | `judge_gemini_20261115-1717` |  |
|  | `judge_gemini_20261116-2004` |  |
| ★ | `judge_gemini_20261116-2140` | team TALES judge (Gemini): students |

## 8. QA plot checks

| | folder | what |
|---|---|---|
| ★ | `qa_gemini-or_20261120-0917` | QA plot check, Gemini: hybrid, hybrid_v2, 4 students |
| ★ | `qa_gemini_20261113-1416` | QA plot check, Gemini (team): Test 2 |
| ★ | `qa_gemini_20261115-1920` | QA plot check (team): onepass |
|  | `qa_gemini_20261116-1204` |  |
|  | `qa_gemini_20261116-1209` |  |
|  | `qa_gemini_20261116-1215` |  |
| ★ | `qa_gemini_20261116-1511` | QA plot check, Gemini (team): Test 1 |
| ★ | `qa_sonnet_20261120-1145` | QA plot check, Sonnet: 5 systems x 30 fair stories |

## 9. Automatic measures and analyses

| | folder | what |
|---|---|---|
|  | `compare_20261111-1657` |  |
|  | `compare_20261112-0443` |  |
|  | `compare_20261112-0748` |  |
| ★ | `compare_20261112-0826` | automatic measures: 9 systems x 30 fair stories |
|  | `compare_20261119-0729` |  |
|  | `compare_20261119-1315` |  |
| ★ | `compare_20261119-1458` | automatic measures: students + teachers |
|  | `detail_loss_20261113-1050.csv` |  |
|  | `detail_loss_20261113-1513.csv` |  |
|  | `leftover_items_20261113-1538.csv` |  |

## 10. Development runs (CSI detector, skeleton)

| | folder | what |
|---|---|---|
|  | `csi_qwen_dev_tune_20261102-1559` |  |
|  | `csi_qwen_dev_tune_20261102-1653` |  |
|  | `csi_qwen_dev_tune_20261103-2316` |  |
|  | `skeleton_qwen_dev_tune_20261102-1407` |  |
|  | `skeleton_qwen_dev_tune_20261102-1601` |  |
|  | `skeleton_qwen_dev_tune_20261102-1727` |  |

## 11. Development runs (prompt tuning, trials)

| | folder | what |
|---|---|---|
|  | `b1_pilot_qwen_b1_try_20261012-1909` |  |
|  | `few_shot_rules_qwen_dev_tune_20261104-0002` |  |
|  | `few_shot_rules_qwen_dev_tune_20261104-0025` |  |
|  | `few_shot_rules_qwen_dev_tune_20261112-0731` |  |
|  | `few_shot_rules_v2-oldR14_qwen_test2_20261112-1953` |  |
|  | `hybrid_qwen_dev_tune_20261112-0747` |  |
|  | `pipeline_critic_qwen_dev_tune_20261104-0031` |  |
|  | `pipeline_critic_qwen_dev_tune_20261104-0058` |  |
|  | `pipeline_critic_qwen_dev_tune_20261104-0120` |  |
|  | `pipeline_critic_qwen_dev_tune_20261111-1327` |  |
|  | `pipeline_critic_v2_qwen_dev_tune_20261112-2130` |  |
|  | `pipeline_critic_v2_qwen_dev_tune_20261112-2158` |  |
|  | `pipeline_onepass_qwen_test2_20261113-1702` |  |
|  | `pipeline_qwen_dev_tune_20261102-1606` |  |
|  | `pipeline_qwen_dev_tune_20261102-1732` |  |
|  | `pipeline_qwen_dev_tune_20261102-1741` |  |
|  | `pipeline_qwen_dev_tune_20261104-0000` |  |
|  | `pipeline_qwen_dev_tune_20261104-0022` |  |
|  | `pipeline_qwen_dev_tune_20261104-0024` |  |
|  | `pipeline_qwen_dev_tune_20261104-0047` |  |
|  | `pipeline_qwen_dev_tune_20261104-0111` |  |
|  | `pipeline_qwen_dev_tune_20261104-0150` |  |
|  | `pipeline_qwen_dev_tune_20261111-1323` |  |
|  | `pipeline_qwen_ids_20261104-1028` |  |
|  | `pipeline_qwen_w3_dev_tune_20261112-0231` |  |
|  | `pipeline_v2_qwen_dev_tune_20261112-1746` |  |
|  | `pipeline_v2_qwen_dev_tune_20261112-2123` |  |
|  | `pipeline_v2_qwen_dev_tune_20261112-2145` |  |
|  | `runs_dev_tune_hybrid.json` |  |
|  | `runs_dev_tune_v2_v3.json` |  |
|  | `w3_dev_tune.log` |  |

## 12. Run lists, logs and tables

| | folder | what |
|---|---|---|
|  | `eda_density.png` |  |
|  | `eda_funnel.png` |  |
|  | `eda_length.png` |  |
|  | `eda_year.png` |  |
|  | `pilot_trace.csv` |  |
|  | `run_all_20261111-0232.log` |  |
|  | `run_all_20261111-0232.log.summary` |  |
|  | `run_all_20261111-0246.log` |  |
|  | `run_all_20261111-0250.log` |  |
|  | `run_all_20261111-0250.log.summary` |  |
|  | `run_all_20261111-1319.log` |  |
|  | `run_all_20261111-1319.log.summary` |  |
|  | `run_all_20261111-1553.log` |  |
|  | `run_all_20261111-1553.log.summary` |  |
|  | `run_all_20261112-0232.log` |  |
|  | `run_all_20261112-0232.log.summary` |  |
|  | `runs_students.json` |  |
|  | `runs_students_gemini.json` |  |
|  | `runs_test2.json` |  |
|  | `story_settings.csv` |  |
