import pytest

from llm import BudgetExceeded, LLMClient, Request, Response, TransientError


class Backend:
    def __init__(self, fail_times=0):
        self.calls, self.fail_times = 0, fail_times

    def __call__(self, req):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TransientError("429")
        return Response("hello", 10, 5, 0.01)


def client(tmp_path, backend, **kw):
    return LLMClient(tmp_path / "cache", tmp_path / "ledger.jsonl", backend=backend, wait_seconds=0, **kw)


def req(text="hi", **kw):
    return Request("m", [{"role": "user", "content": text}], **kw)


def test_second_identical_call_is_free(tmp_path):
    b = Backend()
    c = client(tmp_path, b)
    assert not c.call(req()).cached
    assert c.call(req()).cached and b.calls == 1


def test_different_prompt_model_params_or_seed_are_new_calls(tmp_path):
    b = Backend()
    c = client(tmp_path, b)
    for r in [req("a"), req("b"), req("a", params={"temperature": 1}), req("a", seed=1),
              Request("other", req("a").messages)]:
        c.call(r)
    assert b.calls == 5


def test_ledger_has_one_line_per_call_and_cached_cost_is_zero(tmp_path):
    c = client(tmp_path, Backend())
    c.call(req())
    c.call(req())
    lines = (tmp_path / "ledger.jsonl").read_text().splitlines()
    assert len(lines) == 2 and '"cost": 0.01' in lines[0] and '"cost": 0.0' in lines[1]


def test_token_cap_stops_the_run_but_cached_calls_still_work(tmp_path):
    c = client(tmp_path, Backend(), token_cap=20)
    c.call(req("a"))
    c.call(req("b"))
    with pytest.raises(BudgetExceeded):
        c.call(req("c"))
    assert c.call(req("a")).cached


def test_retries_transient_errors_then_gives_up(tmp_path):
    b = Backend(fail_times=2)
    assert client(tmp_path, b).call(req()).text == "hello" and b.calls == 3
    with pytest.raises(TransientError):
        client(tmp_path / "x", Backend(fail_times=99), max_retries=2).call(req())


def test_ledger_records_provider(tmp_path):
    c = client(tmp_path, lambda r: Response("hi", 1, 1, 0.0, provider="Acme"))
    c.call(req())
    assert '"provider": "Acme"' in (tmp_path / "ledger.jsonl").read_text()
