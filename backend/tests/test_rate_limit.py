def test_rate_limit_enforced_per_key(client):
    created = client.post(
        "/v1/keys",
        json={"name": "tight", "scopes": ["inference"], "rate_limit_rpm": 2},
    ).json()
    headers = {"Authorization": f"Bearer {created['key']}"}
    first = client.get("/v1/models", headers=headers)
    second = client.get("/v1/models", headers=headers)
    third = client.get("/v1/models", headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert third.headers.get("retry-after")
    assert third.json()["error"]["message"] == "Rate limit exceeded"


def test_rate_limit_is_isolated_across_keys(client):
    a = client.post("/v1/keys", json={"name": "a", "scopes": ["inference"], "rate_limit_rpm": 1}).json()
    b = client.post("/v1/keys", json={"name": "b", "scopes": ["inference"], "rate_limit_rpm": 1}).json()
    assert client.get("/v1/models", headers={"x-api-key": a["key"]}).status_code == 200
    assert client.get("/v1/models", headers={"x-api-key": a["key"]}).status_code == 429
    assert client.get("/v1/models", headers={"x-api-key": b["key"]}).status_code == 200
