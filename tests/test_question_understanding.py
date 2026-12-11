from app.agent.nodes.core import understand_question


def test_greeting_does_not_generate_sql():
    result = understand_question({"question": "Hi!"})
    assert "clarification" in result
    assert "revenue" in result["clarification"]


def test_analytics_question_continues():
    result = understand_question({"question": "Which zone has the highest revenue?"})
    assert not result.get("clarification")
