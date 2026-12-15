"""Security tests: unauthorized access, cross-user isolation, private video protection."""
from app.database.seed import DEMO_PASSWORD
from tests.conftest import auth_headers


def test_unauthenticated_access_blocked(client):
    assert client.get("/sports/sessions").status_code == 401
    assert client.get("/infants").status_code == 401
    assert client.get("/notifications").status_code == 401
    assert client.get("/privacy/settings").status_code == 401


def test_cross_user_isolation(client):
    # Register second sports user & second parent
    r1 = client.post(
        "/auth/register",
        json={
            "email": "athlete2@movewise-test.org",
            "password": "UserTwoPass123",
            "full_name": "Athlete Two",
            "role": "sports_user",
        },
    )
    ath2_hdrs = {"Authorization": f"Bearer {r1.json()['access_token']}"}
    ath1_hdrs = auth_headers(client, "athlete.demo@movewise-demo.org", DEMO_PASSWORD)

    ath1_sessions = client.get("/sports/sessions", headers=ath1_hdrs).json()
    assert len(ath1_sessions) >= 1
    target_session_id = ath1_sessions[0]["id"]

    # Athlete 2 cannot view or delete Athlete 1's session
    assert client.get(f"/sports/sessions/{target_session_id}", headers=ath2_hdrs).status_code == 403
    assert client.delete(f"/sports/sessions/{target_session_id}", headers=ath2_hdrs).status_code == 403

    # Parent 2 cannot view Parent 1's infant
    r2 = client.post(
        "/auth/register",
        json={
            "email": "parent2@movewise-test.org",
            "password": "ParentTwoPass123",
            "full_name": "Parent Two",
            "role": "parent",
        },
    )
    p2_hdrs = {"Authorization": f"Bearer {r2.json()['access_token']}"}
    p1_hdrs = auth_headers(client, "parent.demo@movewise-demo.org", DEMO_PASSWORD)
    p1_infants = client.get("/infants", headers=p1_hdrs).json()
    assert len(p1_infants) >= 1
    p1_infant_id = p1_infants[0]["id"]

    assert client.get(f"/infants/{p1_infant_id}", headers=p2_hdrs).status_code == 403
    assert client.get(f"/infants/screening/{p1_infant_id}", headers=p2_hdrs).status_code == 403

    # Parents cannot enter clinician-only assessments
    assert (
        client.post(
            "/infants/clinical",
            headers=p1_hdrs,
            json={
                "infant_id": p1_infant_id,
                "assessment_type": "test",
                "review_status": "reviewed",
                "clinical_notes": "Parent trying to spoof clinician note",
                "clinician_conclusion": "Not allowed",
                "parent_summary": "Not allowed",
            },
        ).status_code
        == 403
    )
