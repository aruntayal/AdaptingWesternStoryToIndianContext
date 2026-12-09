# StoryAdaptation:

Cultural adaptation of Western public-domain stories to a Hindi-belt Indian setting (standard Indian English), its
evaluation, and distillation into a small model. 
We take a Western public-domain story (Grimm, Andersen, O. Henry, Saki, Lawson, Twain, ...)
and rewrite it so that it is set in North India (Uttar Pradesh), in standard Indian English. The plot,
characters and message stay the same; names, places, food, clothes, customs and festivals change.
Then we check how good the adaptation is.

Writing model: Qwen3-235B (OpenRouter). Judge: Gemini 3.1 Pro (a different model family).
Small model for distillation: Qwen3-8B with LoRA, trained on Google Colab.

## Folder description

| Folder / file | Contents |
|---|---|
| `README.md` | this file |
| `Report/` | `progress_report` (submitted progress report) |
| `Src/` | all code (flat), `configs/` (settings, setting labels, LLM roles), `tests/` (119 tests) |
| `Notebook/` | one notebook per step: 01 pilot selection · 02 settings and prompts · 03 zero-shot · 04 pass rule · 05 story EDA · 06 few-shot · 07 CSI and skeleton · 08 detector and pipeline · 09 test runs · 10 student training · 11 Combined student training · importStories |
| `Data/DownloadedStories/` | the 34 Project Gutenberg books as downloaded (+ licences) |
| `Data/Stories/`, `Data/Scenes/` | 873 stories, one file each (+ `index.csv`), and their scene splits |
| `Data/Pilot/`, `Dev/`, `Test/`, `Student/`, `Train/` | the story sets (frozen id lists and selection tables); `Train/` = our 198 training stories, reviewed labels, the three training sets (`few_shot_rules_v2/`, `hybrid_v2/`, `combined/`), evaluation prompts, student outputs and training log; `Student/` = the team's training data |
| `Data/CSI/` | CSI guidelines (frozen), gold annotations by 3 annotators (`gold/annotator_1..3`), LLM drafts, paper forms and scans, sheets |
| `Data/Ratings/` | human ratings: pilot (2 reviewers × 40 adaptations), the Test-1 forms (team) and Test-2 forms (`test_20261118/`, 10 stories × 5 systems), rating keys |
| `Data/KB/` | knowledge bases: DIWALI and DOSA items, CultureBank India norms, and their embeddings |
| `Data/Lexicon/`, `Guide/`, `Examples/`, `Prompts/` | word lists; the adaptation rules R1–R14; the 4 few-shot worked examples; every prompt text and their change log |
| `Result/` | all runs: adaptations of every system, judge scores, QA checks, comparisons, students |
| `requirements.txt`, `run_all.sh` | dependencies; batch runner |

## Setup

    pip install -r requirements.txt

API keys go in a `.env` file in this folder or the folder above it:

    OPENROUTER_API_KEY=...
    GEMINI_API_KEY=...

Every model reply is cached in `results/_cache`, so running a command that was already run gives the
same result again without calling the model and without cost.

## The systems (all with Qwen3-235B unless noted)

| System | Idea |
|---|---|
| zero_shot | one instruction: adapt to the setting, keep the plot |
| zero_shot_rules | + the adaptation rules (ablation) |
| few_shot | + 4 worked examples |
| few_shot_rules (v1: R1–R11, v2: R1–R14) | examples + rules learned from human reviewers |
| hybrid | few_shot_rules + a per-story checklist: the plot's key events and a length target |
| pipeline / pipeline_critic | skeleton → CSI detection → plan (knowledge-base grounded) → scene-by-scene writing (→ critic) |
| pipeline_critic_v2, pipeline_onepass | revised pipelines (role-aware plan/v7, writer v3, critic v5) |
| students (Qwen3-8B + LoRA) | trained on judge-filtered teacher outputs: few_shot_rules_v2, hybrid_v2, combined; plus fsr and P1.1 students |


## Running it

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt     # Python 3.12+; put OPENROUTER_API_KEY (and GEMINI_API_KEY) in .env
python Src/runFewShot.py --rules --rules-version 2 --label qwen --model openrouter/qwen/qwen3-235b-a22b-2507 --set test2
python src/run_zero_shot.py --label qwen --model openrouter/qwen/qwen3-235b-a22b-2507 --set test2
python Src/hybrid.py --rules-version 2 --label qwen --model openrouter/qwen/qwen3-235b-a22b-2507 --set test2
python Src/runPipeline.py --system pipeline_v2 --label qwen --model openrouter/qwen/qwen3-235b-a22b-2507 --set test2
python Src/compareSystems.py --runs Result/runs_students.json           # automatic measures
python Src/cultureJudge.py score --model openrouter/anthropic/claude-sonnet-5.5 --runs Result/runs_test2.json
python Src/qaPlot.py <run folders> --questions Result/qa_gemini_20261116-1511/questions.json
```

The CSI detector on its own, and its score against the human annotation:

```bash
python src/run_csi.py --label qwen --model openrouter/qwen/qwen3-235b-a22b-2507 --set dev_tune
python src/csi_score.py agree data/CSI/gold/annotator_2 data/CSI/gold/annotator_3
python src/csi_score.py score data/CSI/gold/annotator_2 results/csi_<run>/items.jsonl --set dev_tune
```

Evaluate (run names are folder names in results/):
```bash
python src/judge.py <run> <run> ...              TALES errors, fit and plot scores (Gemini)
python src/qa_plot.py <run> <run> ...            plot check: 10 questions on the original, answered on the adaptation
python src/qa_plot.py --resolve results/qa_...   split "changed" answers into adapted / real plot change
python src/pairwise.py <run_a> <run_b>           which keeps more detail, which reads better (both orders)
python src/analyse_judge.py results/judge_...    tables and sign tests (--repeat for stability, --check for precision)
python src/make_judge_check.py results/judge_... the precision sheet for a person to mark
python src/error_breakdown.py results/judge_...  errors by type and by story source
python src/detail_loss.py <run> <run> ...        what is lost when a story is shortened (no model calls)
python src/leftover_items.py <pipeline run> <run> ...  original cultural items still in the adaptation
python src/candle_coverage.py <run> <run> ...    how much Indian cultural content (CANDLE norms) a story shows
```

Student training: `Src/makeTrainData.py` (generate → judge → build) and `Notebook/10_student_colab.ipynb, Notebook/11_train_student_colab.ipynb` on Colab.