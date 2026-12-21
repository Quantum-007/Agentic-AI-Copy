from app.config import get_settings


def test_create_list_and_revoke_key(client):
    created = client.post(
        "/v1/keys",
        json={"name": "ci-bot", "scopes": ["inference", "data"], "rate_limit_rpm": 30},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["key"].startswith("qk_live_")
    assert body["prefix"] == body["key"][:16]
    assert "secret" not in body
    key_id = body["id"]

    listed = client.get("/v1/keys").json()["data"]
    ids = {item["id"] for item in listed}
    assert key_id in ids
    listed_row = next(item for item in listed if item["id"] == key_id)
    assert "key" not in listed_row
    assert listed_row["prefix"] == body["prefix"]

    deleted = client.delete(f"/v1/keys/{key_id}")
    assert deleted.status_code == 200
    remaining = {item["id"] for item in client.get("/v1/keys").json()["data"]}
    assert key_id not in remaining

    reused = client.get("/v1/models", headers={"Authorization": f"Bearer {body['key']}"})
    assert reused.status_code == 401


def test_invalid_key_rejected(client):
    response = client.get("/v1/models", headers={"x-api-key": "qk_live_not_a_real_key"})
    assert response.status_code == 401


def test_require_auth_blocks_anonymous(client, monkeypatch):
    monkeypatch.setenv("QUANTUM_REQUIRE_AUTH", "true")
    get_settings.cache_clear()
    # Recreate settings used by auth module via cache clear; authenticate reads get_settings().
    response = client.get("/v1/models")
    assert response.status_code == 401
    ok = client.get("/v1/models", headers={"Authorization": "Bearer qk_live_quantum_demo_console"})
    assert ok.status_code == 200
    monkeypatch.setenv("QUANTUM_REQUIRE_AUTH", "false")
    get_settings.cache_clear()


def test_scope_enforcement(client):
    created = client.post(
        "/v1/keys",
        json={"name": "data-only", "scopes": ["data"], "rate_limit_rpm": 60},
    ).json()
    denied = client.post(
        "/v1/chat/completions",
        headers={"Authorization": f"Bearer {created['key']}"},
        json={"model": "quantum-core-70b", "messages": [{"role": "user", "content": "hi"}]},
    )
    assert denied.status_code == 403
    allowed = client.get(
        "/v1/data/silicon/ppa",
        headers={"Authorization": f"Bearer {created['key']}"},
    )
    assert allowed.status_code == 200


def test_delete_missing_key(client):
    response = client.delete("/v1/keys/key_missing")
    assert response.status_code == 404
