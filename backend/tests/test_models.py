def test_models_catalog_includes_quantum_and_frontier(client):
    response = client.get("/v1/models")
    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "list"
    ids = {item["id"] for item in body["data"]}
    assert "quantum-core-70b" in ids
    assert "quantum-grid-13b" in ids
    assert "openai/gpt-4.1" in ids
    sample = next(item for item in body["data"] if item["id"] == "quantum-grid-13b")
    quantum = sample["quantum"]
    assert quantum["latency_ms"] > 0
    assert quantum["cost_per_1m_input"] > 0
    assert quantum["context_window"] >= 16000
    assert "forecasting" in quantum["capabilities"]
    assert "grid" in quantum["domains"]
