from __future__ import annotations

import uuid
from typing import Any

from app.catalog import (
    MODELS,
    detect_domain,
    estimate_cost_usd,
    estimate_tokens,
    get_model,
    live_latency_ms,
)
from app.schemas import RouteRequest

STRATEGIES = ("cost_optimal", "latency_first", "quality_max", "domain_auto")
BASELINE_MODEL_ID = "openai/gpt-4.1"


def _prompt_from_request(request: RouteRequest) -> str:
    if request.prompt:
        return request.prompt
    if request.messages:
        parts: list[str] = []
        for message in request.messages:
            content = message.content
            if isinstance(content, str):
                parts.append(content)
            elif isinstance(content, list):
                parts.append(" ".join(str(item) for item in content))
        return "\n".join(parts)
    return ""


def _eligible(model: dict[str, Any], request: RouteRequest) -> bool:
    required = set(request.required_capabilities or ["chat"])
    if not required.issubset(set(model["capabilities"])):
        return False
    blended = (model["cost_per_1m_input"] + model["cost_per_1m_output"]) / 2
    if request.max_cost_per_1m is not None and blended > request.max_cost_per_1m:
        return False
    if request.max_latency_ms is not None and model["latency_ms"] > request.max_latency_ms:
        return False
    return True


def _score(
    model: dict[str, Any],
    strategy: str,
    domain: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> float:
    cost = estimate_cost_usd(model, prompt_tokens, completion_tokens)
    latency = float(model["latency_ms"])
    quality = float(model["quality_score"])
    domain_match = 1.0 if domain in model["domains"] else 0.0
    general_match = 1.0 if "general" in model["domains"] else 0.0

    if strategy == "cost_optimal":
        # Prefer cheap models, then quality as a light tie-break.
        return round(1000.0 - cost * 1_000_000 + quality * 5.0, 6)
    if strategy == "latency_first":
        return round(1000.0 - latency + quality * 2.0, 6)
    if strategy == "quality_max":
        return round(quality * 1000.0 - cost * 10_000.0, 6)
    # domain_auto: domain specialists win on matching workloads; otherwise quality.
    specialist_bonus = 80.0 if domain_match and model["kind"] == "domain" else 0.0
    general_bonus = 12.0 if domain == "general" and general_match else 0.0
    return round(quality * 100.0 + specialist_bonus + general_bonus - latency / 100.0, 6)


def route_request(request: RouteRequest) -> dict[str, Any]:
    if request.strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy: {request.strategy}")

    prompt = _prompt_from_request(request)
    domain = detect_domain(prompt)
    prompt_tokens = max(estimate_tokens(prompt), 8)
    completion_tokens = max(1, request.expected_completion_tokens)

    if request.preferred_model:
        preferred = get_model(request.preferred_model)
        if preferred is None:
            raise KeyError(request.preferred_model)

    candidates = [model for model in MODELS if _eligible(model, request)]
    if not candidates:
        raise LookupError("No models satisfy the requested constraints")

    scored: list[dict[str, Any]] = []
    for model in candidates:
        score = _score(model, request.strategy, domain, prompt_tokens, completion_tokens)
        scored.append(
            {
                "model": model["id"],
                "display_name": model["display_name"],
                "score": score,
                "estimated_cost_usd": estimate_cost_usd(model, prompt_tokens, completion_tokens),
                "estimated_latency_ms": live_latency_ms(model),
                "quality_score": model["quality_score"],
                "domains": list(model["domains"]),
                "kind": model["kind"],
            }
        )

    scored.sort(key=lambda item: (-item["score"], item["model"]))

    if request.preferred_model:
        preferred_rows = [row for row in scored if row["model"] == request.preferred_model]
        if preferred_rows:
            scored = preferred_rows + [row for row in scored if row["model"] != request.preferred_model]

    selected = scored[0]
    fallback_chain = [row["model"] for row in scored[1:4]]
    baseline_model = get_model(BASELINE_MODEL_ID)
    assert baseline_model is not None
    baseline_cost = estimate_cost_usd(baseline_model, prompt_tokens, completion_tokens)
    selected_cost = selected["estimated_cost_usd"]
    savings_pct = 0.0
    if baseline_cost > 0:
        savings_pct = round(max(0.0, (baseline_cost - selected_cost) / baseline_cost * 100.0), 2)

    explanation = _explain(request.strategy, domain, selected, fallback_chain, savings_pct)

    return {
        "id": "route_" + uuid.uuid4().hex[:16],
        "object": "route.decision",
        "strategy": request.strategy,
        "domain": domain,
        "selected_model": selected["model"],
        "score": selected["score"],
        "estimated_cost_usd": selected_cost,
        "estimated_latency_ms": selected["estimated_latency_ms"],
        "estimated_tokens": {"prompt": prompt_tokens, "completion": completion_tokens},
        "fallback_chain": fallback_chain,
        "candidates": scored,
        "explanation": explanation,
        "baseline": {
            "model": BASELINE_MODEL_ID,
            "estimated_cost_usd": baseline_cost,
            "savings_pct": savings_pct,
        },
    }


def _explain(
    strategy: str,
    domain: str,
    selected: dict[str, Any],
    fallback_chain: list[str],
    savings_pct: float,
) -> str:
    fallback = ", ".join(fallback_chain) if fallback_chain else "none"
    if strategy == "cost_optimal":
        reason = (
            f"cost_optimal ranked {selected['model']} first because it minimizes estimated "
            f"token cost (${selected['estimated_cost_usd']:.6f}) while remaining eligible."
        )
    elif strategy == "latency_first":
        reason = (
            f"latency_first ranked {selected['model']} first because its published p50 latency "
            f"is the lowest among eligible models."
        )
    elif strategy == "quality_max":
        reason = (
            f"quality_max ranked {selected['model']} first because it has the highest quality "
            f"score ({selected['quality_score']}) among eligible models."
        )
    else:
        if domain == "general":
            reason = (
                f"domain_auto classified the prompt as general and selected {selected['model']} "
                f"for the best quality/latency balance."
            )
        else:
            reason = (
                f"domain_auto classified the prompt as {domain} and selected {selected['model']} "
                f"as the matching specialist."
            )
    return (
        f"{reason} Estimated savings versus {BASELINE_MODEL_ID}: {savings_pct:.2f}%. "
        f"Fallback chain: {fallback}."
    )
