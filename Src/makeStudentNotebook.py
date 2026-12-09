import nbformat as nbf

from config import ROOT

MD, CODE = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell

cells = [
    MD("""# 10 · Train the student model (small Qwen + LoRA) and generate its adaptations

**What this does**
1. Loads the training data built by `python Src/makeTrainData.py build` (`train.jsonl`, `val.jsonl`) and the
   30 fair-story prompts (`eval_prompts.jsonl`).
2. Generates adaptations with the **untrained** small model (the "student zero-shot" reference).
3. Fine-tunes it with LoRA (Unsloth, 4-bit) on the judge-filtered teacher outputs, with loss only on the answer.
4. Generates adaptations with the **trained** student.
5. Saves both output files and the LoRA adapter. Back on your machine:
   `python Src/makeTrainData.py import <file> --name <name>`, then score with `compareSystems.py` and `cultureJudge.py`.

**Before you start**
- There are three training sets: `combined` (the better teacher output per story, train this first), `hybrid_v2` and
  `few_shot_rules_v2`. Copy the folders from `StoryAdaptation/Data/Train/` (each has `train.jsonl`, `val.jsonl`,
  `eval_prompts.jsonl`) into a Google Drive folder `StoryAdaptation_train/` (Colab), or into one Kaggle dataset.
  Set `TEACHER` in the first cell and run the notebook; then change `TEACHER` and run it again for the next student.
- **Colab:** Runtime → Change runtime type → GPU (**L4** or **A100**; T4 also works, slower).
- **Kaggle:** Settings → Accelerator → GPU T4 x2; Internet on; add the dataset.
- Run once with `SMOKE_TEST = True` (about 10 minutes) to check that everything works, then set it to `False`.

**Times (rough), Qwen3-8B, 5 epochs:** training on about 150 examples: A100 about 40–60 min, L4 about 1.5–2 h (T4: too
slow for 8B with long stories; use A100/L4). Each generation pass (50 stories: Test, Dev held-out, Test 2): about 50–80 min on L4, 30–40 min on A100. The
untrained-model pass runs only once: the second teacher's run reuses its file."""),
    CODE("""# ---- settings ----
TEACHER    = "combined"                           # training set: "combined", "hybrid_v2" or "few_shot_rules_v2" (one run each)
MODEL_NAME = "unsloth/Qwen3-8B"                   # the same student as the team's earlier student runs (thinking switched off below)
RUN_NAME   = f"qwen3_8b_{TEACHER}"                # used in output file names
SMOKE_TEST = True                                 # True: 10 training steps, 2 stories generated. Then set False.
MAX_SEQ    = 8192                                 # prompt (~2.8k tokens) + story (~2.5k tokens) fits
EPOCHS     = 5                                    # as the team's best student (e5r32): 2 epochs / rank 16 still copied ~80% of the source
BEST_EPOCH = False                                # False: keep the LAST epoch (as the team's students). True: lowest validation loss,
                                                  # which tends to pick an early epoch, and early epochs copy more of the source
LR         = 2e-4
LORA_R     = 32
GEN_BATCH  = 0                                    # stories generated at once; 0 = by GPU memory (A100: 4, L4/T4: 1)
MAX_NEW    = 4500                                 # tokens per generated story
SEED       = 3407"""),
    CODE("""# ---- where am I, and where are the files ----
import os, sys, json, pathlib
IN_COLAB  = "google.colab" in sys.modules
IN_KAGGLE = os.path.exists("/kaggle")
if IN_COLAB:
    from google.colab import drive
    drive.mount("/content/drive")
    DATA = pathlib.Path("/content/drive/MyDrive/StoryAdaptation_train") / TEACHER
    OUT  = DATA.parent / "out"
elif IN_KAGGLE:
    DATA = next(pathlib.Path("/kaggle/input").glob(f"*/{TEACHER}/train.jsonl")).parent
    OUT  = pathlib.Path("/kaggle/working/out")
else:
    DATA = pathlib.Path("Data/Train") / TEACHER; OUT = DATA.parent / "out"
OUT.mkdir(parents=True, exist_ok=True)
for f in ("train.jsonl", "val.jsonl", "eval_prompts.jsonl"):
    assert (DATA / f).exists(), f"missing {DATA / f}"
print("data:", DATA, "| outputs:", OUT)
!nvidia-smi --query-gpu=name,memory.total --format=csv"""),
    CODE("""# ---- install (about 2-4 minutes) ----
!pip install -q unsloth
# If Unsloth complains about versions, restart the runtime once and run the cells again."""),
    CODE("""# ---- load the model (4-bit) ----
from unsloth import FastLanguageModel, is_bfloat16_supported
import torch
torch.manual_seed(SEED)
model, tokenizer = FastLanguageModel.from_pretrained(model_name=MODEL_NAME, max_seq_length=MAX_SEQ, load_in_4bit=True)
tokenizer.padding_side = "left"   # for batched generation
if tokenizer.pad_token is None:
    tokenizer.pad_token = tokenizer.eos_token
print(MODEL_NAME, "loaded; bf16:", is_bfloat16_supported())
GPU_GIB = torch.cuda.get_device_properties(0).total_memory / 2**30
if not GEN_BATCH:
    GEN_BATCH = 4 if GPU_GIB > 35 else 1   # 22 GB (L4) runs out of memory with 4 long stories at once
print(f"GPU {torch.cuda.get_device_name(0)}, {GPU_GIB:.0f} GiB: generating {GEN_BATCH} stories at a time")"""),
    CODE("""# ---- read the data and check lengths ----
def read(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]

def chat(messages, generation=False):
    # enable_thinking=False matters only for hybrid-thinking models (Qwen3-1.7B); other templates ignore it
    return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=generation, enable_thinking=False)

train, val, prompts = read(DATA / "train.jsonl"), read(DATA / "val.jsonl"), read(DATA / "eval_prompts.jsonl")
def n_tokens(e): return len(tokenizer(chat(e["messages"]))["input_ids"])
lengths = [n_tokens(e) for e in train]
too_long = sum(x > MAX_SEQ for x in lengths)
print(f"train {len(train)} examples, val {len(val)}, eval prompts {len(prompts)}")
print(f"tokens per example: min {min(lengths)}, median {sorted(lengths)[len(lengths)//2]}, max {max(lengths)}; over {MAX_SEQ}: {too_long}")
train = [e for e, n in zip(train, lengths) if n <= MAX_SEQ]
val = [e for e in val if n_tokens(e) <= MAX_SEQ]
if SMOKE_TEST:
    prompts = prompts[:2]"""),
    CODE("""# ---- generation helper (used before and after training) ----
import time
def generate_all(tag):
    FastLanguageModel.for_inference(model)
    path = OUT / f"student_outputs_{tag}{'_smoke' if SMOKE_TEST else ''}.jsonl"   # smoke-test files kept apart
    done = {(r["set"], r["story_id"]) for r in read(path)} if path.exists() else set()   # resume after a disconnect
    todo = [p for p in prompts if (p["set"], p["story_id"]) not in done]
    t0 = time.time()
    for i in range(0, len(todo), GEN_BATCH):
        batch = todo[i:i + GEN_BATCH]
        enc = tokenizer([chat(p["messages"], generation=True) for p in batch], return_tensors="pt", padding=True).to("cuda")
        with torch.no_grad():
            out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=True, temperature=0.7, top_p=0.8, top_k=20)
        with open(path, "a", encoding="utf-8") as f:
            for p, seq in zip(batch, out):
                text = tokenizer.decode(seq[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
                f.write(json.dumps({"set": p["set"], "story_id": p["story_id"], "text": text,
                                    "model": f"{MODEL_NAME} ({tag})"}, ensure_ascii=False) + "\\n")
        print(f"{tag}: {min(i + GEN_BATCH, len(todo))}/{len(todo)} stories, {time.time() - t0:.0f}s")
    print("written", path)
    return path"""),
    MD("""## Student zero-shot (before training)
The same small model with the same prompt and no training: the reference that shows what the training adds."""),
    CODE("""base_file = generate_all("qwen3_8b_base")   # the same file for both teachers: the second run skips it (resumes)"""),
    MD("""## Fine-tune with LoRA
Loss is computed on the adapted story only (`train_on_responses_only`), not on the prompt."""),
    CODE("""from datasets import Dataset
from trl import SFTTrainer, SFTConfig
from unsloth.chat_templates import train_on_responses_only
import inspect

model = FastLanguageModel.get_peft_model(
    model, r=LORA_R, lora_alpha=LORA_R, lora_dropout=0, bias="none",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    use_gradient_checkpointing="unsloth", random_state=SEED)
FastLanguageModel.for_training(model)
tokenizer.padding_side = "right"   # for training

to_ds = lambda rows: Dataset.from_list([{"text": chat(e["messages"])} for e in rows])
train_ds, val_ds = to_ds(train), to_ds(val)

cfg = dict(dataset_text_field="text", per_device_train_batch_size=1, gradient_accumulation_steps=8,
           num_train_epochs=EPOCHS, learning_rate=LR, warmup_ratio=0.05, lr_scheduler_type="linear",
           weight_decay=0.01, optim="adamw_8bit", logging_steps=2, eval_strategy="epoch", save_strategy="epoch",
           bf16=is_bfloat16_supported(), fp16=not is_bfloat16_supported(), seed=SEED,
           output_dir=str(OUT / f"ckpt_{RUN_NAME}"), report_to="none")
params = inspect.signature(SFTConfig).parameters        # the length argument was renamed in newer TRL versions
cfg["max_length" if "max_length" in params else "max_seq_length"] = MAX_SEQ
if SMOKE_TEST:
    cfg.update(max_steps=10, eval_strategy="no", save_strategy="no")
elif BEST_EPOCH:  # keep the epoch with the lowest validation loss instead of the last one
    cfg.update(load_best_model_at_end=True, metric_for_best_model="eval_loss", greater_is_better=False, save_total_limit=2)
trainer_kw = dict(model=model, train_dataset=train_ds, eval_dataset=val_ds, args=SFTConfig(**cfg))
trainer_kw["processing_class" if "processing_class" in inspect.signature(SFTTrainer).parameters else "tokenizer"] = tokenizer
trainer = SFTTrainer(**trainer_kw)
trainer = train_on_responses_only(trainer, instruction_part="<|im_start|>user\\n", response_part="<|im_start|>assistant\\n")
stats = trainer.train()
print(stats)"""),
    CODE("""# ---- loss curve ----
import matplotlib.pyplot as plt
hist = trainer.state.log_history
tr = [(h["step"], h["loss"]) for h in hist if "loss" in h]
ev = [(h["step"], h["eval_loss"]) for h in hist if "eval_loss" in h]
plt.plot(*zip(*tr), label="train")
if ev: plt.plot(*zip(*ev), "o-", label="val")
plt.xlabel("step"); plt.ylabel("loss"); plt.legend(); plt.title(RUN_NAME)
plt.savefig(OUT / f"loss_{RUN_NAME}.png", dpi=120); plt.show()
json.dump(hist, open(OUT / f"log_history_{RUN_NAME}.json", "w"), indent=1)"""),
    MD("""## Trained student (after training)"""),
    CODE("""import gc
model.save_pretrained(OUT / f"lora_{RUN_NAME}"); tokenizer.save_pretrained(OUT / f"lora_{RUN_NAME}")   # save first
print("adapter saved to", OUT / f"lora_{RUN_NAME}")
del trainer                                   # free the training memory before generating
gc.collect(); torch.cuda.empty_cache()
print(f"free GPU memory: {torch.cuda.mem_get_info()[0] / 2**30:.1f} GiB")
tokenizer.padding_side = "left"
lora_file = generate_all(RUN_NAME)"""),
    MD("""## Next, on your machine
1. Download from `StoryAdaptation_train/out/` into `StoryAdaptation/Data/Train/`: `student_outputs_qwen3_8b_base.jsonl`,
   `student_outputs_qwen3_8b_combined.jsonl`, `student_outputs_qwen3_8b_hybrid_v2.jsonl` and
   `student_outputs_qwen3_8b_few_shot_rules_v2.jsonl` (the ones you trained).
2. Import them as run folders:

        python Src/makeTrainData.py import Data/Train/student_outputs_qwen3_8b_base.jsonl --name qwen3_8b_base
        python Src/makeTrainData.py import Data/Train/student_outputs_qwen3_8b_few_shot_rules_v2.jsonl --name qwen3_8b_fsr2
        python Src/makeTrainData.py import Data/Train/student_outputs_qwen3_8b_hybrid_v2.jsonl --name qwen3_8b_hybrid2
        python Src/makeTrainData.py import Data/Train/student_outputs_qwen3_8b_combined.jsonl --name qwen3_8b_combined

3. Add the new folders to `RUNS` in `Src/compareSystems.py` (systems `student_qwen3_8b_base`, `student_qwen3_8b_fsr2`,
   `student_qwen3_8b_hybrid2`)
   and score: `python Src/compareSystems.py` and `python Src/cultureJudge.py score --model openrouter/anthropic/claude-sonnet-5.5`.

Smoke-test outputs end in `_smoke.jsonl`: ignore them. If a real generation run is interrupted, run the cell again: it resumes where it stopped."""),
]

nb = nbf.v4.new_notebook()
nb["cells"] = cells
nb["metadata"] = {"accelerator": "GPU", "colab": {"gpuType": "L4"},
                  "kernelspec": {"name": "python3", "display_name": "Python 3"}}
path = ROOT / "Notebook" / "10_train_student_colab.ipynb"
nbf.write(nb, path)
print("written", path)
