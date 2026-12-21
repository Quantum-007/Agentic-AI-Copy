def test_chat_completions_openai_shape(client):
    response = client.post(
        "/v1/chat/completions",
        json={
            "model": "quantum-core-70b",
            "messages": [{"role": "user", "content": "Hello Quantum"}],
            "max_tokens": 128,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["object"] == "chat.completion"
    assert body["model"] == "quantum-core-70b"
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert body["choices"][0]["message"]["content"]
    assert body["usage"]["total_tokens"] == body["usage"]["prompt_tokens"] + body["usage"]["completion_tokens"]
    assert body["quantum"]["mode"] == "mock"


def test_chat_completions_auto_routes_with_strategy_header(client):
    response = client.post(
        "/v1/chat/completions",
        headers={"x-quantum-strategy": "domain_auto"},
        json={
            "model": "auto",
            "messages": [
                {
                    "role": "user",
                    "content": "Inspect Maryland feeder load and PJM LMP for Pepco.",
                }
            ],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["model"] == "quantum-grid-13b"
    assert body["quantum"]["strategy"] == "domain_auto"
    assert body["quantum"]["routing"]["selected_model"] == "quantum-grid-13b"


def test_chat_completions_unknown_model(client):
    response = client.post(
        "/v1/chat/completions",
        json={"model": "nope", "messages": [{"role": "user", "content": "hi"}]},
    )
    assert response.status_code == 404


def test_chat_completions_rejects_empty_messages(client):
    response = client.post("/v1/chat/completions", json={"model": "auto", "messages": []})
    assert response.status_code == 400


def test_chat_completions_is_deterministic_for_same_prompt(client):
    payload = {
        "model": "quantum-silicon-34b",
        "messages": [{"role": "user", "content": "Report PPA deltas for the RISC-V core."}],
    }
    first = client.post("/v1/chat/completions", json=payload).json()
    second = client.post("/v1/chat/completions", json=payload).json()
    assert first["choices"][0]["message"]["content"] == second["choices"][0]["message"]["content"]
