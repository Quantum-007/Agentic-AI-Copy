from __future__ import annotations

import hashlib
import time
from copy import deepcopy
from typing import Any

# Deterministic catalog. Live latency is a bounded jitter around the published p50
# so the console can show "live" numbers without making routing tests flaky.
MODELS: list[dict[str, Any]] = [
    {
        "id": "quantum-core-70b",
        "display_name": "Quantum Core 70B",
        "owned_by": "quantum",
        "provider": "quantum",
        "kind": "foundation",
        "context_window": 128000,
        "latency_ms": 420,
        "cost_per_1m_input": 0.80,
        "cost_per_1m_output": 2.40,
        "quality_score": 0.91,
        "capabilities": ["chat", "reasoning", "code", "tools", "json"],
        "domains": ["general"],
        "upstream": None,
    },
    {
        "id": "quantum-reason-32b",
        "display_name": "Quantum Reason 32B",
        "owned_by": "quantum",
        "provider": "quantum",
        "kind": "foundation",
        "context_window": 65536,
        "latency_ms": 560,
        "cost_per_1m_input": 1.10,
        "cost_per_1m_output": 3.30,
        "quality_score": 0.935,
        "capabilities": ["chat", "reasoning", "code", "tools", "json"],
        "domains": ["general"],
        "upstream": None,
    },
    {
        "id": "quantum-grid-13b",
        "display_name": "Quantum Grid 13B",
        "owned_by": "quantum",
        "provider": "quantum",
        "kind": "domain",
        "context_window": 32768,
        "latency_ms": 180,
        "cost_per_1m_input": 0.25,
        "cost_per_1m_output": 0.75,
        "quality_score": 0.88,
        "capabilities": ["chat", "forecasting", "telemetry", "json"],
        "domains": ["grid", "energy"],
        "upstream": None,
    },
    {
        "id": "quantum-aero-8b",
        "display_name": "Quantum Aero 8B",
        "owned_by": "quantum",
        "provider": "quantum",
        "kind": "domain",
        "context_window": 16384,
        "latency_ms": 140,
        "cost_per_1m_input": 0.18,
        "cost_per_1m_output": 0.54,
        "quality_score": 0.84,
        "capabilities": ["chat", "telemetry", "safety", "json"],
        "domains": ["drone", "inspection"],
        "upstream": None,
    },
    {
        "id": "quantum-silicon-34b",
        "display_name": "Quantum Silicon 34B",
        "owned_by": "quantum",
        "provider": "quantum",
        "kind": "domain",
        "context_window": 65536,
        "latency_ms": 310,
        "cost_per_1m_input": 0.55,
        "cost_per_1m_output": 1.65,
        "quality_score": 0.90,
        "capabilities": ["chat", "code", "eda", "reasoning", "json"],
        "domains": ["silicon", "eda"],
        "upstream": None,
    },
    {
        "id": "openai/gpt-4.1",
        "display_name": "GPT-4.1",
        "owned_by": "openai",
        "provider": "openai",
        "kind": "frontier",
        "context_window": 1047576,
        "latency_ms": 780,
        "cost_per_1m_input": 2.00,
        "cost_per_1m_output": 8.00,
        "quality_score": 0.96,
        "capabilities": ["chat", "reasoning", "code", "tools", "vision", "json"],
        "domains": ["general"],
        "upstream": "openai",
    },
    {
        "id": "anthropic/claude-sonnet-4",
        "display_name": "Claude Sonnet 4",
        "owned_by": "anthropic",
        "provider": "anthropic",
        "kind": "frontier",
        "context_window": 200000,
        "latency_ms": 640,
        "cost_per_1m_input": 3.00,
        "cost_per_1m_output": 15.00,
        "quality_score": 0.955,
        "capabilities": ["chat", "reasoning", "code", "tools", "vision", "json"],
        "domains": ["general"],
        "upstream": "anthropic",
    },
    {
        "id": "google/gemini-2.5-pro",
        "display_name": "Gemini 2.5 Pro",
        "owned_by": "google",
        "provider": "google",
        "kind": "frontier",
        "context_window": 1048576,
        "latency_ms": 710,
        "cost_per_1m_input": 1.25,
        "cost_per_1m_output": 10.00,
        "quality_score": 0.945,
        "capabilities": ["chat", "reasoning", "code", "tools", "vision", "json"],
        "domains": ["general"],
        "upstream": "google",
    },
    {
        "id": "meta/llama-3.3-70b",
        "display_name": "Llama 3.3 70B",
        "owned_by": "meta",
        "provider": "groq",
        "kind": "open",
        "context_window": 131072,
        "latency_ms": 260,
        "cost_per_1m_input": 0.59,
        "cost_per_1m_output": 0.79,
        "quality_score": 0.86,
        "capabilities": ["chat", "code", "tools", "json"],
        "domains": ["general"],
        "upstream": "groq",
    },
]

MODEL_INDEX = {model["id"]: model for model in MODELS}

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "grid": (
        "grid",
        "pjm",
        "lmp",
        "feeder",
        "pepco",
        "bge",
        "delmarva",
        "smeco",
        "potomac edison",
        "utility",
        "regd",
        "tariff",
        "substation",
        "maryland",
        "mw",
        "mvar",
    ),
    "drone": (
        "drone",
        "uav",
        "turbine",
        "inspection",
        "safety envelope",
        "blade",
        "nacelle",
        "waypoint",
        "airspeed",
        "rotor",
    ),
    "silicon": (
        "rtl",
        "ppa",
        "verilog",
        "systemverilog",
        "asic",
        "fpga",
        "timing",
        "synthesis",
        "netlist",
        "place and route",
        "silicon",
        "eda",
        "sta",
    ),
}


def live_latency_ms(model: dict[str, Any], now: float | None = None) -> int:
    """Bounded live jitter so catalog latency looks current but stays testable."""
    ts = int(now if now is not None else time.time())
    bucket = ts // 15
    digest = hashlib.sha256(f"{model['id']}:{bucket}".encode()).hexdigest()
    jitter = (int(digest[:4], 16) % 41) - 20
    return max(40, int(model["latency_ms"]) + jitter)


def detect_domain(text: str) -> str:
    haystack = text.lower()
    scores = {domain: 0 for domain in DOMAIN_KEYWORDS}
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for keyword in keywords:
            if keyword in haystack:
                scores[domain] += 1
    best = max(scores, key=lambda domain: (scores[domain], domain))
    return best if scores[best] > 0 else "general"


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def estimate_cost_usd(model: dict[str, Any], prompt_tokens: int, completion_tokens: int) -> float:
    cost = (
        prompt_tokens * model["cost_per_1m_input"] + completion_tokens * model["cost_per_1m_output"]
    ) / 1_000_000
    return round(cost, 8)


def public_model(model: dict[str, Any], now: float | None = None) -> dict[str, Any]:
    payload = deepcopy(model)
    payload.pop("upstream", None)
    live = live_latency_ms(model, now=now)
    return {
        "id": model["id"],
        "object": "model",
        "created": 1735689600,
        "owned_by": model["owned_by"],
        "quantum": {
            "display_name": model["display_name"],
            "provider": model["provider"],
            "kind": model["kind"],
            "context_window": model["context_window"],
            "latency_ms": live,
            "latency_p50_ms": model["latency_ms"],
            "cost_per_1m_input": model["cost_per_1m_input"],
            "cost_per_1m_output": model["cost_per_1m_output"],
            "quality_score": model["quality_score"],
            "capabilities": list(model["capabilities"]),
            "domains": list(model["domains"]),
        },
    }


def get_model(model_id: str) -> dict[str, Any] | None:
    return MODEL_INDEX.get(model_id)
