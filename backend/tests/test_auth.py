"""Authentication and RBAC tests."""
from app.database.seed import DEMO_PASSWORD


def test_register_login_logout_flow(client):
    # Register new sports user
    reg = client.post(
        "/auth/register",
        json={
            "email": "new.athlete@movewise-test.org",
            "password": "StrongPass123",
            "full_name": "Test Athlete",
            "role": "sports_user",
        },
    )
    assert reg.status_code == 201, reg.text
    data = reg.json()
    assert data["user"]["email"] == "new.athlete@movewise-test.org"
    token = data["access_token"]

    # Me endpoint works
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "sports_user"

    # Logout invalidates token via token_version bump
    out = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out.status_code == 200
    me_after = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_invalid_credentials_rejected(client):
    resp = client.post(
        "/auth/login",
        json={"email": "athlete.demo@movewise-demo.org", "password": "WrongPassword99"},
    )
    assert resp.status_code == 401


def test_role_permissions_enforced(client):
    login = client.post(
        "/auth/login",
        json={"email": "athlete.demo@movewise-demo.org", "password": DEMO_PASSWORD},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Sports user cannot access admin audit logs or infant profiles
    assert client.get("/privacy/audit-logs", headers=headers).status_code == 403
    assert client.get("/infants", headers=headers).status_code == 403
