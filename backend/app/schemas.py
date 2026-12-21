from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


Strategy = Literal["cost_optimal", "latency_first", "quality_max", "domain_auto"]
Scope = Literal["inference", "data", "usage", "keys", "admin"]


class ChatMessage(BaseModel):
    role: str
    content: str | list[Any] | None = None


class RouteRequest(BaseModel):
    prompt: str | None = None
    messages: list[ChatMessage] | None = None
    strategy: Strategy = "domain_auto"
    required_capabilities: list[str] = Field(default_factory=lambda: ["chat"])
    max_cost_per_1m: float | None = None
    max_latency_ms: int | None = None
    preferred_model: str | None = None
    expected_completion_tokens: int = 256


class ChatCompletionRequest(BaseModel):
    model: str | None = "auto"
    messages: list[ChatMessage]
    temperature: float | None = 0.2
    max_tokens: int | None = 256
    stream: bool | None = False
    user: str | None = None


class CreateKeyRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    scopes: list[Scope] = Field(default_factory=lambda: ["inference", "data", "usage"])
    rate_limit_rpm: int = Field(default=120, ge=1, le=10000)
