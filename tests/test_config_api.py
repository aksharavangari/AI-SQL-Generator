from sqlgen import config


def test_gemini_api_key_from_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert config.gemini_api_key() == "test-key"


def test_gemini_api_key_empty_when_unset(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    # No secrets.toml in test env; should return empty string safely.
    assert config.gemini_api_key() == ""


def test_gemini_api_key_strips_whitespace(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "  test-key  ")
    assert config.gemini_api_key() == "test-key"
