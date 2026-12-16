import pytest


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    """Tests never reach the network, even if a key is set on this machine."""
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
