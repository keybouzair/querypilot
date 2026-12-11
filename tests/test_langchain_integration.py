import os
import sys
import types

from app.agent.llm import generate_sql


def test_gemini_uses_langchain_adapter(monkeypatch):
    captured = {}

    class FakeModel:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        def invoke(self, prompt):
            captured["prompt"] = prompt
            return types.SimpleNamespace(content="```sql\nSELECT * FROM transactions\n```")

    fake_module = types.SimpleNamespace(ChatGoogleGenerativeAI=FakeModel)
    monkeypatch.setitem(sys.modules, "langchain_google_genai", fake_module)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "gemini-test")
    assert generate_sql("show transactions", "schema") == "SELECT * FROM transactions"
    assert captured["model"] == "gemini-test"
    assert captured["google_api_key"] == "test-key"
