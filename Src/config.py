import os
from pathlib import Path

import yaml

from llm import LLMClient

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
DATA = ROOT / "Data"
RESULT = ROOT / "Result"
CONFIGS = SRC / "configs"

RAW = DATA / "DownloadedStories"
STORIES = DATA / "Stories"
SCENES = DATA / "Scenes"
PILOT = DATA / "Pilot"
LEXICON_DIR = DATA / "Lexicon"
RATINGS = DATA / "Ratings"
CACHE = RESULT / "_cache"


def load_env(*paths) -> None:
    """Read KEY=value lines from .env files into the environment, first file first.
    By default the project's own .env, then the one in the folder above it, then the one at the drive root (C:\\.env)."""
    for path in paths or (ROOT / ".env", ROOT.parent / ".env", Path(ROOT.anchor) / ".env"):
        if not Path(path).exists():
            continue
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                if value.strip():
                    os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()


def load_yaml(path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def load_llm_config() -> dict:
    return load_yaml(CONFIGS / "llm.yaml")


def model_for(role: str) -> str:
    return load_llm_config()["roles"][role]["model"]


KEYS = {"gemini/": "GEMINI_API_KEY", "openrouter/": "OPENROUTER_API_KEY", "openai/": "OPENAI_API_KEY"}


def key_name(model: str) -> str | None:
    """The environment variable that holds the API key for this model, if we know it."""
    return next((v for k, v in KEYS.items() if model.startswith(k)), None)


def provider_params(model: str) -> dict:
    """Request params that pin an OpenRouter model to the providers named for it in llm.yaml."""
    for role in load_llm_config()["roles"].values():
        if role["model"] == model and role.get("provider"):
            return {"extra_body": {"provider": {"order": role["provider"], "allow_fallbacks": False}}}
    return {}


def make_client(run_id: str) -> LLMClient:
    cfg = load_llm_config()["limits"]
    return LLMClient(CACHE / "llm", CACHE / "ledger" / f"{run_id}.jsonl",
                     token_cap=cfg["per_run_token_cap"], max_retries=cfg["max_retries"])
