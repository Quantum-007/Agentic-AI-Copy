def test_route_cost_optimal_picks_lowest_cost(client):
    response = client.post(
        "/v1/route",
        json={"prompt": "Summarize this paragraph.", "strategy": "cost_optimal"},
    )
    assert response.status_code == 200
    body = response.json()
    selected = body["selected_model"]
    selected_cost = body["estimated_cost_usd"]
    for candidate in body["candidates"]:
        assert candidate["estimated_cost_usd"] >= selected_cost - 1e-12
    assert selected == body["candidates"][0]["model"]
    assert body["fallback_chain"]
    assert "cost_optimal" in body["explanation"]
    assert body["baseline"]["model"] == "openai/gpt-4.1"
    assert body["baseline"]["savings_pct"] >= 0


def test_route_latency_first_picks_fastest(client):
    response = client.post(
        "/v1/route",
        json={"prompt": "Ping.", "strategy": "latency_first"},
    )
    assert response.status_code == 200
    body = response.json()
    selected = next(item for item in body["candidates"] if item["model"] == body["selected_model"])
    # Live latency jitters, so assert against published catalog ordering via score rank.
    assert body["selected_model"] == "quantum-aero-8b"
    assert selected["score"] == max(item["score"] for item in body["candidates"])


def test_route_quality_max_picks_highest_quality(client):
    response = client.post(
        "/v1/route",
        json={"prompt": "Write a proof.", "strategy": "quality_max"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["selected_model"] == "openai/gpt-4.1"
    qualities = [item["quality_score"] for item in body["candidates"]]
    selected = next(item for item in body["candidates"] if item["model"] == body["selected_model"])
    assert selected["quality_score"] == max(qualities)


def test_route_domain_auto_selects_grid_specialist(client):
    response = client.post(
        "/v1/route",
        json={
            "prompt": "Forecast PJM LMP and RegD prices for the BGE feeder in Maryland.",
            "strategy": "domain_auto",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["domain"] == "grid"
    assert body["selected_model"] == "quantum-grid-13b"
    assert "specialist" in body["explanation"]


def test_route_domain_auto_selects_drone_and_silicon(client):
    drone = client.post(
        "/v1/route",
        json={"prompt": "Is the turbine inspection drone inside the safety envelope?", "strategy": "domain_auto"},
    ).json()
    silicon = client.post(
        "/v1/route",
        json={"prompt": "Optimize RTL to PPA for this Verilog ASIC block.", "strategy": "domain_auto"},
    ).json()
    assert drone["selected_model"] == "quantum-aero-8b"
    assert silicon["selected_model"] == "quantum-silicon-34b"


def test_route_unknown_preferred_model(client):
    response = client.post(
        "/v1/route",
        json={"prompt": "hello", "strategy": "quality_max", "preferred_model": "does-not-exist"},
    )
    assert response.status_code == 404


def test_route_constraint_filters_models(client):
    response = client.post(
        "/v1/route",
        json={
            "prompt": "hello",
            "strategy": "quality_max",
            "max_latency_ms": 200,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["selected_model"] == "quantum-grid-13b"
    for candidate in body["candidates"]:
        assert candidate["model"] in {"quantum-aero-8b", "quantum-grid-13b"}
