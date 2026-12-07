from unittest.mock import AsyncMock, patch


def get_auth_headers(client, email="test@uptimecore.dev", password="Password123"):
    client.post("/auth/register", json={"email": email, "password": password})
    res = client.post(
        "/auth/login",
        data={"username": email, "password": password},
    )
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client):
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"


def test_register_login_and_duplicate_conflict(client):
    payload = {"email": "user1@example.com", "password": "StrongPassword1"}
    res1 = client.post("/auth/register", json=payload)
    assert res1.status_code == 201
    assert res1.json()["email"] == "user1@example.com"

    # Duplicate email must return 409 Conflict
    res2 = client.post("/auth/register", json=payload)
    assert res2.status_code == 409

    # Valid login returns JWT bearer token
    login_res = client.post(
        "/auth/login",
        data={"username": payload["email"], "password": payload["password"]},
    )
    assert login_res.status_code == 200
    assert login_res.json()["token_type"] == "bearer"


def test_monitor_crud_and_tenant_isolation(client):
    user_a_headers = get_auth_headers(client, "usera@example.com")
    user_b_headers = get_auth_headers(client, "userb@example.com")

    # User A creates a monitor
    create_res = client.post(
        "/monitors",
        json={"name": "GitHub API", "url": "https://api.github.com"},
        headers=user_a_headers,
    )
    assert create_res.status_code == 201
    monitor_id = create_res.json()["id"]

    # User B should NOT see User A's monitor
    list_b = client.get("/monitors", headers=user_b_headers)
    assert list_b.status_code == 200
    assert list_b.json() == []

    # User B cannot delete User A's monitor
    del_b = client.delete(f"/monitors/{monitor_id}", headers=user_b_headers)
    assert del_b.status_code == 404

    # User A can delete their own monitor
    del_a = client.delete(f"/monitors/{monitor_id}", headers=user_a_headers)
    assert del_a.status_code == 204


@patch(
    "app.services.pinger.execute_single_http_check",
    new_callable=AsyncMock,
    return_value=(200, 42.5, True),
)
def test_ping_monitor_and_sql_summary(mock_http_check, client):
    headers = get_auth_headers(client, "pinger@example.com")

    create_res = client.post(
        "/monitors",
        json={"name": "Example Service", "url": "https://example.com"},
        headers=headers,
    )
    monitor_id = create_res.json()["id"]

    # Trigger single ping
    ping_res = client.post(f"/monitors/{monitor_id}/ping", headers=headers)
    assert ping_res.status_code == 200
    assert ping_res.json()["status_code"] == 200
    assert ping_res.json()["latency_ms"] == 42.5
    assert ping_res.json()["is_up"] is True

    # Verify aggregated summary
    summary_res = client.get("/monitors/summary", headers=headers)
    assert summary_res.status_code == 200
    summary = summary_res.json()[0]
    assert summary["total_pings"] == 1
    assert summary["successful_pings"] == 1
    assert summary["uptime_percentage"] == 100.0
    assert summary["avg_latency_ms"] == 42.5