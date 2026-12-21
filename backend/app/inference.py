from __future__ import annotations

import hashlib
import time
import uuid
from typing import Any

import httpx

from app.catalog import detect_domain, estimate_tokens, get_model
from app.config import Settings, get_settings
from app.routing import route_request
from app.schemas import ChatCompletionRequest, ChatMessage, RouteRequest


def message_text(messages: list[ChatMessage]) -> str:
    parts: list[str] = []
    for message in messages:
        content = message.content
        if isinstance(content, str):
            parts.append(content)
        elif isinstance(content, list):
            parts.append(" ".join(str(item) for item in content))
    return "\n".join(parts)


def mock_completion(model_id: str, prompt: str, max_tokens: int) -> str:
    domain = detect_domain(prompt)
    digest = hashlib.sha256(f"{model_id}:{prompt}".encode()).hexdigest()[:8]
    snippets = {
        "grid": (
            "Maryland feeder telemetry is within the published envelope. "
            "PJM LMP is being driven by congestion on the western interface; "
            "RegD mileage remains elevated on the BGE and Pepco nodes. "
            "Recommend holding non-critical charging until the next 5-minute LMP print."
        ),
        "drone": (
            "Inspection mission remains inside the safety envelope. "
            "Blade-root clearance is nominal, wind is below the abort threshold, "
            "and the return-to-home corridor is clear. Continue the current orbit "
            "and flag any leading-edge erosion above 12 mm."
        ),
        "silicon": (
            "RTL-to-PPA sweep shows the timing-critical path is still the decode-to-ALU arc. "
            "A modest retiming plus clock-gate insertion improves performance with a small "
            "area increase and lower dynamic power versus the unconstrained baseline."
        ),
        "general": (
            "Quantum Infra routed this request through the local deterministic inference path. "
            "The gateway can fail over across Quantum domain models and frontier endpoints "
            "while metering tokens, latency, and cost."
        ),
    }
    body = snippets.get(domain, snippets["general"])
    text = f"[{model_id} #{digest}] {body}"
    # Keep completions bounded by max_tokens without depending on a tokenizer.
    char_budget = max(32, max_tokens * 4)
    return text[:char_budget]


def _upstream_available(model: dict[str, Any], settings: Settings) -> bool:
    upstream = model.get("upstream")
    if upstream == "openai":
        return bool(settings.openai_api_key)
    if upstream == "anthropic":
        return bool(settings.anthropic_api_key)
    if upstream == "google":
        return bool(settings.google_api_key)
    if upstream == "groq":
        return bool(settings.groq_api_key)
    return False


async def _proxy_openai_compatible(
    *,
    base_url: str,
    api_key: str,
    model_id: str,
    payload: dict[str, Any],
) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(f"{base_url.rstrip('/')}/chat/completions", json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        data["model"] = model_id
        return data


async def _proxy_anthropic(
    *,
    settings: Settings,
    model_id: str,
    messages: list[ChatMessage],
    max_tokens: int,
    temperature: float | None,
) -> dict[str, Any]:
    system = ""
    converted = []
    for message in messages:
        content = message.content if isinstance(message.content, str) else str(message.content)
        if message.role == "system":
            system = content
            continue
        converted.append({"role": message.role, "content": content})
    headers = {
        "x-api-key": settings.anthropic_api_key or "",
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    body: dict[str, Any] = {
        "model": model_id.split("/", 1)[-1],
        "max_tokens": max_tokens,
        "messages": converted,
    }
    if system:
        body["system"] = system
    if temperature is not None:
        body["temperature"] = temperature
    async with httpx.AsyncClient(timeout=45.0) as client:
        response = await client.post(
            f"{settings.anthropic_base_url.rstrip('/')}/messages",
            json=body,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()
    text = ""
    for block in data.get("content", []):
        if block.get("type") == "text":
            text += block.get("text", "")
    usage = data.get("usage", {})
    return {
        "id": data.get("id", "chatcmpl_" + uuid.uuid4().hex[:12]),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model_id,
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": text},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": usage.get("input_tokens", 0),
            "completion_tokens": usage.get("output_tokens", 0),
            "total_tokens": usage.get("input_tokens", 0) + usage.get("output_tokens", 0),
        },
    }


async def complete_chat(
    request: ChatCompletionRequest,
    strategy: str | None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    settings = get_settings()
    prompt = message_text(request.messages)
    requested_model = request.model or "auto"
    routing_meta: dict[str, Any] | None = None
    fallback_used = False
    attempted: list[str] = []

    if requested_model in (None, "", "auto"):
        decision = route_request(
            RouteRequest(
                messages=request.messages,
                strategy=strategy or "domain_auto",  # type: ignore[arg-type]
                expected_completion_tokens=request.max_tokens or 256,
            )
        )
        routing_meta = decision
        chain = [decision["selected_model"], *decision["fallback_chain"]]
    else:
        if get_model(requested_model) is None:
            raise KeyError(requested_model)
        chain = [requested_model]
        if strategy:
            decision = route_request(
                RouteRequest(
                    messages=request.messages,
                    strategy=strategy,  # type: ignore[arg-type]
                    preferred_model=requested_model,
                    expected_completion_tokens=request.max_tokens or 256,
                )
            )
            routing_meta = decision
            chain = [requested_model, *[m for m in decision["fallback_chain"] if m != requested_model]]

    last_error: Exception | None = None
    for index, model_id in enumerate(chain):
        attempted.append(model_id)
        model = get_model(model_id)
        if model is None:
            continue
        try:
            result = await _invoke_model(model, request, prompt, settings)
            if index > 0:
                fallback_used = True
            result["model"] = model_id
            result["quantum"] = {
                "mode": result.pop("_mode", "mock"),
                "strategy": strategy or (routing_meta or {}).get("strategy"),
                "fallback_used": fallback_used,
                "attempted_models": attempted,
                "routing": routing_meta,
            }
            return result, {
                "model": model_id,
                "strategy": strategy or (routing_meta or {}).get("strategy"),
                "fallback_used": fallback_used,
                "prompt_tokens": result["usage"]["prompt_tokens"],
                "completion_tokens": result["usage"]["completion_tokens"],
            }
        except Exception as exc:  # noqa: BLE001 - fallback chain must swallow upstream errors
            last_error = exc
            continue

    raise RuntimeError(f"All models in the fallback chain failed: {last_error}")


async def _invoke_model(
    model: dict[str, Any],
    request: ChatCompletionRequest,
    prompt: str,
    settings: Settings,
) -> dict[str, Any]:
    max_tokens = request.max_tokens or 256
    if _upstream_available(model, settings):
        upstream = model.get("upstream")
        if upstream == "openai":
            payload = {
                "model": model["id"].split("/", 1)[-1],
                "messages": [message.model_dump() for message in request.messages],
                "temperature": request.temperature,
                "max_tokens": max_tokens,
            }
            data = await _proxy_openai_compatible(
                base_url=settings.openai_base_url,
                api_key=settings.openai_api_key or "",
                model_id=model["id"],
                payload=payload,
            )
            data["_mode"] = "proxy"
            return data
        if upstream == "groq":
            payload = {
                "model": "llama-3.3-70b-versatile",
                "messages": [message.model_dump() for message in request.messages],
                "temperature": request.temperature,
                "max_tokens": max_tokens,
            }
            data = await _proxy_openai_compatible(
                base_url=settings.groq_base_url,
                api_key=settings.groq_api_key or "",
                model_id=model["id"],
                payload=payload,
            )
            data["_mode"] = "proxy"
            return data
        if upstream == "anthropic":
            data = await _proxy_anthropic(
                settings=settings,
                model_id=model["id"],
                messages=request.messages,
                max_tokens=max_tokens,
                temperature=request.temperature,
            )
            data["_mode"] = "proxy"
            return data
        if upstream == "google":
            # Keep Google on the deterministic mock unless a compatible OpenAI gateway is configured.
            pass

    content = mock_completion(model["id"], prompt, max_tokens)
    prompt_tokens = estimate_tokens(prompt)
    completion_tokens = estimate_tokens(content)
    return {
        "id": "chatcmpl_" + uuid.uuid4().hex[:16],
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model["id"],
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }
        ],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        },
        "_mode": "mock",
    }
