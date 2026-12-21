def test_maryland_grid_covers_all_utilities(client):
    response = client.get("/v1/data/grid/maryland")
    assert response.status_code == 200
    body = response.json()
    ids = {item["id"] for item in body["utilities"]}
    assert ids == {"pepco-md", "bge", "delmarva", "potomac-edison", "smeco"}
    pepco = next(item for item in body["utilities"] if item["id"] == "pepco-md")
    assert pepco["feeders"]
    assert "lmp_usd_per_mwh" in pepco["pjm"]
    assert "regd" in pepco["pjm"]
    assert pepco["pjm"]["lmp_usd_per_mwh"]["total"] != 0


def test_maryland_grid_filters(client):
    response = client.get("/v1/data/grid/maryland", params={"utility": "bge", "feeder_id": "BGE-2201"})
    assert response.status_code == 200
    body = response.json()
    assert len(body["utilities"]) == 1
    assert body["utilities"][0]["id"] == "bge"
    assert [feeder["id"] for feeder in body["utilities"][0]["feeders"]] == ["BGE-2201"]


def test_maryland_grid_unknown_utility(client):
    response = client.get("/v1/data/grid/maryland", params={"utility": "unknown-utility"})
    assert response.status_code == 404


def test_drone_missions_include_safety_envelope(client):
    response = client.get("/v1/data/drone/missions")
    assert response.status_code == 200
    body = response.json()
    assert len(body["missions"]) >= 3
    mission = body["missions"][0]
    assert "telemetry" in mission
    assert mission["safety_envelope"]["state"] in {"nominal", "caution", "breach"}
    assert "min_blade_clearance_m" in mission["safety_envelope"]["limits"]


def test_drone_missions_filter_status(client):
    response = client.get("/v1/data/drone/missions", params={"status": "in_flight"})
    assert response.status_code == 200
    missions = response.json()["missions"]
    assert missions
    assert all(item["status"] == "in_flight" for item in missions)


def test_silicon_ppa_benchmarks(client):
    response = client.get("/v1/data/silicon/ppa")
    assert response.status_code == 200
    body = response.json()
    assert body["flow"] == "rtl-to-ppa"
    assert len(body["benchmarks"]) >= 3
    row = body["benchmarks"][0]
    assert "baseline" in row and "optimized" in row and "delta" in row
    assert row["optimized"]["performance_mhz"] >= row["baseline"]["performance_mhz"]


def test_silicon_ppa_filter_design(client):
    response = client.get("/v1/data/silicon/ppa", params={"design": "aes128-iterative"})
    assert response.status_code == 200
    rows = response.json()["benchmarks"]
    assert len(rows) == 1
    assert rows[0]["design"] == "aes128-iterative"
