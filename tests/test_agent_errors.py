from app.agent.nodes import core


def test_provider_failure_is_safe_for_ui(monkeypatch):
    monkeypatch.setattr(core, "generate_sql", lambda *_: (_ for _ in ()).throw(RuntimeError("secret provider failure")))
    result = core.generate({"question": "revenue", "schema_context": "schema"})
    assert result["error"] == "The AI provider is temporarily unavailable. Please try again in a moment."
    assert "secret" not in result["error"]
