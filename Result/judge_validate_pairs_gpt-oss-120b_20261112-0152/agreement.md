# Pairwise judge validation on the pilot (2026-11-12 01:52)

Judge: openrouter/openai/gpt-oss-120b, prompt culture_pair/v1, each pair asked in both orders. gemini vs qwen, 20 stories rated (0 failed).

Stories where the reviewers prefer one adaptation (sum of fit differs): 15
- judge agrees: 5
- judge disagrees: 2
- judge undecided (split or same): 8
- sign test, agree vs disagree (one-sided): p = 0.2266
- same answer in both orders: 10/20 stories

Reviewers prefer gemini in 15, qwen in 0, equal in 5. Judge prefers gemini in 7, qwen in 3, undecided in 10.

| story | reviewers' fit, gemini minus qwen | judge (+1 gemini, -1 qwen) | votes (order 1, order 2) |
|---|---|---|---|
| andersen_the_little_match_girl | +2 | 0 | [1, -1] |
| barrie_auld_licht_davit_lunan_s_political_reminiscences | +0 | 0 | [-1, 1] |
| chopin_bayou_madame_celestin_s_divorce | +2 | 0 | [1, -1] |
| gale_friendship_village_covers_for_seven | +3 | -1 | [-1, -1] |
| grimm_doctor_knowall | +3 | 0 | [1, -1] |
| grimm_little_red_cap_little_red_riding_hood | +0 | 1 | [1, 1] |
| grimm_rumpelstiltskin | +4 | 1 | [1, 1] |
| grimm_the_pink | +2 | 1 | [1, 1] |
| grimm_the_wedding_of_mrs_fox | +2 | -1 | [-1, -1] |
| lawson_billy_boils_baldy_thompson | +5 | 0 | [1, -1] |
| lawson_billy_boils_steelman_s_pupil | +4 | 1 | [1, 1] |
| o_henry_by_courier | +3 | 1 | [1, 1] |
| o_henry_man_about_town | +0 | 1 | [1, 1] |
| saki_beasts_a_defensive_diamond | +1 | 0 | [1, -1] |
| saki_beasts_down_pens | +0 | 0 | [1, -1] |
| saki_beasts_the_forbidden_buzzards | +3 | 1 | [1, 1] |
| saki_beasts_the_treasure_ship | +4 | 0 | [-1, 1] |
| twain_a_fine_old_man | +2 | 0 | [1, -1] |
| twain_riley_newspaper_correspondent | +0 | -1 | [-1, -1] |
| twain_the_story_of_the_bad_little_boy | +1 | 0 | [1, -1] |
