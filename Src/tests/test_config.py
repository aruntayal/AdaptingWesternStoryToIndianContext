import config


def test_roles_resolve():
    assert config.model_for("open_generator").startswith("openrouter/")


def test_make_client_uses_config_caps():
    c = config.make_client("t1")
    assert c.token_cap == config.load_llm_config()["limits"]["per_run_token_cap"]


def test_provider_pin_only_when_a_provider_is_named(monkeypatch):
    cfg = {"roles": {"a": {"model": "openrouter/x/y", "provider": ["Acme"]},
                     "b": {"model": "openrouter/x/z", "provider": []}}}
    monkeypatch.setattr(config, "load_llm_config", lambda: cfg)
    assert config.provider_params("openrouter/x/y") == {"extra_body": {"provider": {"order": ["Acme"], "allow_fallbacks": False}}}
    assert config.provider_params("openrouter/x/z") == {}
    assert config.provider_params("gemini/g") == {}


def test_env_file_fills_missing_keys_only(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("# keys\nA_KEY=one\nB_KEY=\nC_KEY=\"three\"\nSET_KEY=new\n", encoding="utf-8")
    monkeypatch.setenv("SET_KEY", "old")
    monkeypatch.delenv("A_KEY", raising=False); monkeypatch.delenv("B_KEY", raising=False); monkeypatch.delenv("C_KEY", raising=False)
    config.load_env(f)
    import os
    assert os.environ["A_KEY"] == "one" and os.environ["C_KEY"] == "three"
    assert "B_KEY" not in os.environ and os.environ["SET_KEY"] == "old"


def test_key_name_by_model_prefix():
    assert config.key_name("gemini/gemini-2.5-pro") == "GEMINI_API_KEY"
    assert config.key_name("openrouter/qwen/x") == "OPENROUTER_API_KEY"
    assert config.key_name("local/model") is None
