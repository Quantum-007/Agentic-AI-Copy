def test_usage_meters_inference_and_latency(client):
    client.post(
        "/v1/chat/completions",
        json={
            "model": "quantum-core-70b",
            "messages": [{"role": "user", "content": "Meter this request please."}],
        },
    )
    client.post("/v1/route", json={"prompt": "Meter routing", "strategy": "latency_first"})
    client.get("/v1/data/grid/maryland")

    usage = client.get("/v1/usage")
    assert usage.status_code == 200
    body = usage.json()
    assert body["requests"] >= 3
    assert body["tokens"]["total"] > 0
    assert body["latency_ms"]["p50"] >= 0
    assert body["latency_ms"]["p95"] >= body["latency_ms"]["p50"]
    assert body["cost_usd"] > 0
    models = {row["model"] for row in body["by_model"]}
    assert "quantum-core-70b" in models
    routes = {row["route"] for row in body["by_route"]}
    assert "/v1/chat/completions" in routes
    assert "/v1/route" in routes
    assert "/v1/data/grid/maryland" in routes
    assert body["timeseries"]
