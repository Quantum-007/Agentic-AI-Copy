def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "quantum-infra"


def test_openapi(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    spec = response.json()
    paths = spec["paths"]
    for path in [
        "/v1/models",
        "/v1/route",
        "/v1/chat/completions",
        "/v1/data/grid/maryland",
        "/v1/data/drone/missions",
        "/v1/data/silicon/ppa",
        "/v1/keys",
        "/v1/usage",
        "/healthz",
    ]:
        assert path in paths
