import pytest

from homedash.grok import GrokClient, GrokError


def test_chat_parses_response(monkeypatch):
    c = GrokClient(api_key="test")
    seen = {}

    def fake_post(path, payload):
        seen["path"], seen["payload"] = path, payload
        return {"choices": [{"message": {"content": "hi"}}]}

    monkeypatch.setattr(c, "_post", fake_post)
    assert c.ask("yo", system="s") == "hi"
    assert seen["path"] == "/chat/completions"
    assert seen["payload"]["messages"][0]["role"] == "system"


def test_missing_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(GrokError):
        GrokClient().ask("x")
