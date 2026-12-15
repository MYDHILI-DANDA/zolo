"""AI Assistant tests: context isolation, rule-based fallback, and history."""
from app.database.seed import DEMO_PASSWORD
from tests.conftest import auth_headers


def test_assistant_sports_and_infant_isolation(client):
    athlete_hdrs = auth_headers(client, "athlete.demo@movewise-demo.org", DEMO_PASSWORD)
    parent_hdrs = auth_headers(client, "parent.demo@movewise-demo.org", DEMO_PASSWORD)

    # Sports user can chat in sports context
    s_chat = client.post(
        "/assistant/chat",
        headers=athlete_hdrs,
        json={"module_context": "sports", "message": "Explain my latest squat measurements"},
    )
    assert s_chat.status_code == 200, s_chat.text
    assert s_chat.json()["provider_mode"] == "rule_fallback"
    assert "Rule-Based Assistant" in s_chat.json()["assistant_message"]["content"]

    # Sports user is blocked from infant context
    s_blocked = client.post(
        "/assistant/chat",
        headers=athlete_hdrs,
        json={"module_context": "infant", "message": "Tell me about infant flags"},
    )
    assert s_blocked.status_code == 403

    # Parent can chat in infant context, blocked from sports context
    p_chat = client.post(
        "/assistant/chat",
        headers=parent_hdrs,
        json={"module_context": "infant", "message": "Why was a video marked inconclusive?"},
    )
    assert p_chat.status_code == 200
    assert "inconclusive" in p_chat.json()["assistant_message"]["content"].lower()

    p_blocked = client.post(
        "/assistant/chat",
        headers=parent_hdrs,
        json={"module_context": "sports", "message": "Analyze my squat"},
    )
    assert p_blocked.status_code == 403
