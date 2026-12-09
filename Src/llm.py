import hashlib
import json
import threading
import time
from pathlib import Path


class BudgetExceeded(Exception):
    pass


class TransientError(Exception):
    """Raised by a backend for errors worth retrying (rate limit, timeout)."""


class Request:
    """One model call: the model name, the chat messages, the settings and the seed."""

    def __init__(self, model, messages, params=None, seed=None):
        self.model = model
        self.messages = messages
        if params is None:
            params = {}
        self.params = params
        self.seed = seed

    def prompt_hash(self):
        text = json.dumps(self.messages, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(text.encode()).hexdigest()

    def key(self):
        # the cache file name: the same model, prompt, settings and seed always give the same key
        blob = json.dumps([self.model, self.prompt_hash(), self.params, self.seed], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()


class Response:
    """One reply, with its token counts and cost."""

    def __init__(self, text, prompt_tokens=0, completion_tokens=0, cost=0.0, cached=False, provider=""):
        self.text = text
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.cost = cost
        self.cached = cached
        self.provider = provider

    def to_dict(self):
        return {"text": self.text, "prompt_tokens": self.prompt_tokens,
                "completion_tokens": self.completion_tokens, "cost": self.cost,
                "cached": self.cached, "provider": self.provider}


def litellm_backend(req):
    import httpx
    import litellm

    settings = dict(req.params)
    if req.seed is not None:
        settings["seed"] = req.seed
    timeout = settings.pop("timeout", 600)  # long Gemini Pro replies need time
    retry_errors = (litellm.RateLimitError, litellm.Timeout, litellm.ServiceUnavailableError,
                    litellm.APIConnectionError,
                    litellm.APIError,  # connection dropped in the middle of a reply
                    httpx.TimeoutException, httpx.TransportError)  # network errors that litellm lets through
    try:
        # drop_params: Gemini has no seed
        r = litellm.completion(model=req.model, messages=req.messages, drop_params=True, timeout=timeout, **settings)
    except retry_errors as e:
        raise TransientError(str(e)) from e
    try:
        cost = float(litellm.completion_cost(completion_response=r))
    except Exception:  # price unknown: log 0
        cost = 0.0

    provider = getattr(r, "provider", None)
    if not provider:
        extra = getattr(r, "model_extra", None)
        if extra:
            provider = extra.get("provider")
    if not provider:
        provider = ""

    text = r.choices[0].message.content
    if text is None:
        text = ""
    return Response(text, r.usage.prompt_tokens, r.usage.completion_tokens, cost, provider=provider)


class LLMClient:
    def __init__(self, cache_dir, ledger_path, backend=litellm_backend, token_cap=None,
                 max_retries=3, wait_seconds=2.0):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ledger_path = Path(ledger_path)
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.backend = backend
        self.token_cap = token_cap
        self.max_retries = max_retries
        self.wait_seconds = wait_seconds
        self.tokens_used = 0
        self.lock = threading.Lock()  # judges call from several threads: one ledger line at a time

    def cached(self, req):
        """The saved reply for this request, or None."""
        path = self.cache_dir / (req.key() + ".json")
        if not path.exists():
            return None
        saved = json.loads(path.read_text(encoding="utf-8"))
        saved["cached"] = True
        return Response(**saved)

    def call(self, req, role=""):
        resp = self.cached(req)
        if resp is None:
            if self.token_cap and self.tokens_used >= self.token_cap:
                raise BudgetExceeded(f"token cap {self.token_cap} reached")
            resp = self.call_with_retries(req)
            path = self.cache_dir / (req.key() + ".json")
            path.write_text(json.dumps(resp.to_dict(), ensure_ascii=False), encoding="utf-8")
            self.tokens_used += resp.prompt_tokens + resp.completion_tokens

        cost = resp.cost
        if resp.cached:
            cost = 0.0
        line = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "role": role, "model": req.model,
                "prompt_tokens": resp.prompt_tokens, "completion_tokens": resp.completion_tokens,
                "cost": cost, "cached": resp.cached, "provider": resp.provider}
        with self.lock, self.ledger_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(line) + "\n")
        return resp

    def call_with_retries(self, req):
        for attempt in range(self.max_retries + 1):
            try:
                return self.backend(req)
            except TransientError:
                if attempt == self.max_retries:
                    raise
                time.sleep(self.wait_seconds * 2 ** attempt)
