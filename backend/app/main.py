from __future__ import annotations

import time
import uuid
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.auth import require_data, require_inference, require_keys, require_usage
from app.catalog import MODELS, estimate_cost_usd, get_model, public_model
from app.config import get_settings
from app.data_feeds import drone_missions, maryland_grid_snapshot, silicon_ppa
from app.inference import complete_chat
from app.routing import route_request
from app.schemas import ChatCompletionRequest, CreateKeyRequest, RouteRequest
from app.store import UsageEvent, store

settings = get_settings()

app = FastAPI(
    title="Quantum Infra",
    version=__version__,
    description="Inference, model routing, and physical-world data APIs.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list + ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["x-request-id", "x-ratelimit-remaining"],
)


@app.middleware("http")
async def attach_request_id(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or "req_" + uuid.uuid4().hex[:16]
    request.state.request_id = request_id
    started = time.perf_counter()
    response = await call_next(request)
    response.headers["x-request-id"] = request_id
    remaining = getattr(request.state, "rate_limit_remaining", None)
    if remaining is not None:
        response.headers["x-ratelimit-remaining"] = str(remaining)
    response.headers["x-response-time-ms"] = f"{(time.perf_counter() - started) * 1000:.2f}"
    return response


def _record(
    request: Request,
    *,
    route: str,
    status: int,
    started: float,
    model: str | None = None,
    strategy: str | None = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    fallback_used: bool = False,
) -> None:
    key = getattr(request.state, "api_key", None)
    cost = 0.0
    if model:
        catalog_model = get_model(model)
        if catalog_model:
            cost = estimate_cost_usd(catalog_model, prompt_tokens, completion_tokens)
    store.record_usage(
        UsageEvent(
            ts=time.time(),
            request_id=getattr(request.state, "request_id", ""),
            route=route,
            model=model,
            strategy=strategy,
            status=status,
            latency_ms=(time.perf_counter() - started) * 1000,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
            key_id=key.id if key else None,
            fallback_used=fallback_used,
        )
    )


@app.get("/")
def root() -> dict[str, Any]:
    return {
        "name": "Quantum Infra",
        "version": __version__,
        "docs": "/docs",
        "healthz": "/healthz",
    }


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    return {"status": "ok", "service": "quantum-infra", "version": __version__}


@app.get("/v1/models")
def list_models(
    request: Request,
    _: Any = Depends(require_inference),
) -> dict[str, Any]:
    started = time.perf_counter()
    payload = {"object": "list", "data": [public_model(model) for model in MODELS]}
    _record(request, route="/v1/models", status=200, started=started)
    return payload


@app.post("/v1/route")
def route(
    body: RouteRequest,
    request: Request,
    _: Any = Depends(require_inference),
) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        decision = route_request(body)
    except KeyError as exc:
        _record(request, route="/v1/route", status=404, started=started, strategy=body.strategy)
        raise HTTPException(status_code=404, detail=f"Unknown model: {exc.args[0]}") from exc
    except LookupError as exc:
        _record(request, route="/v1/route", status=422, started=started, strategy=body.strategy)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        _record(request, route="/v1/route", status=400, started=started, strategy=body.strategy)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    _record(
        request,
        route="/v1/route",
        status=200,
        started=started,
        model=decision["selected_model"],
        strategy=decision["strategy"],
        prompt_tokens=decision["estimated_tokens"]["prompt"],
        completion_tokens=0,
    )
    return decision


@app.post("/v1/chat/completions")
async def chat_completions(
    body: ChatCompletionRequest,
    request: Request,
    _: Any = Depends(require_inference),
    x_quantum_strategy: str | None = Header(default=None, alias="x-quantum-strategy"),
) -> dict[str, Any]:
    started = time.perf_counter()
    if not body.messages:
        raise HTTPException(status_code=400, detail="messages must not be empty")
    if x_quantum_strategy and x_quantum_strategy not in {
        "cost_optimal",
        "latency_first",
        "quality_max",
        "domain_auto",
    }:
        raise HTTPException(status_code=400, detail="Invalid x-quantum-strategy")
    try:
        result, meta = await complete_chat(body, x_quantum_strategy)
    except KeyError as exc:
        _record(request, route="/v1/chat/completions", status=404, started=started)
        raise HTTPException(status_code=404, detail=f"Unknown model: {exc.args[0]}") from exc
    except Exception as exc:  # noqa: BLE001
        _record(request, route="/v1/chat/completions", status=502, started=started)
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    _record(
        request,
        route="/v1/chat/completions",
        status=200,
        started=started,
        model=meta["model"],
        strategy=meta.get("strategy"),
        prompt_tokens=meta["prompt_tokens"],
        completion_tokens=meta["completion_tokens"],
        fallback_used=meta["fallback_used"],
    )
    return result


@app.get("/v1/data/grid/maryland")
def grid_maryland(
    request: Request,
    _: Any = Depends(require_data),
    utility: str | None = Query(default=None),
    feeder_id: str | None = Query(default=None),
) -> dict[str, Any]:
    started = time.perf_counter()
    payload = maryland_grid_snapshot(utility=utility, feeder_id=feeder_id)
    if utility and not payload["utilities"]:
        _record(request, route="/v1/data/grid/maryland", status=404, started=started)
        raise HTTPException(status_code=404, detail="Unknown utility")
    _record(request, route="/v1/data/grid/maryland", status=200, started=started)
    return payload


@app.get("/v1/data/drone/missions")
def drone_mission_feed(
    request: Request,
    _: Any = Depends(require_data),
    status: str | None = Query(default=None),
    mission_id: str | None = Query(default=None),
) -> dict[str, Any]:
    started = time.perf_counter()
    payload = drone_missions(status=status, mission_id=mission_id)
    _record(request, route="/v1/data/drone/missions", status=200, started=started)
    return payload


@app.get("/v1/data/silicon/ppa")
def silicon_ppa_feed(
    request: Request,
    _: Any = Depends(require_data),
    design: str | None = Query(default=None),
) -> dict[str, Any]:
    started = time.perf_counter()
    payload = silicon_ppa(design=design)
    if design and not payload["benchmarks"]:
        _record(request, route="/v1/data/silicon/ppa", status=404, started=started)
        raise HTTPException(status_code=404, detail="Unknown design")
    _record(request, route="/v1/data/silicon/ppa", status=200, started=started)
    return payload


def _public_key(record) -> dict[str, Any]:
    return {
        "id": record.id,
        "name": record.name,
        "prefix": record.prefix,
        "scopes": record.scopes,
        "rate_limit_rpm": record.rate_limit_rpm,
        "created_at": record.created_at,
        "last_used_at": record.last_used_at,
        "revoked": record.revoked,
    }


@app.post("/v1/keys")
def create_key(
    body: CreateKeyRequest,
    request: Request,
    _: Any = Depends(require_keys),
) -> dict[str, Any]:
    started = time.perf_counter()
    record, raw = store.create_key(body.name, list(body.scopes), body.rate_limit_rpm)
    _record(request, route="/v1/keys", status=200, started=started)
    payload = _public_key(record)
    payload["key"] = raw
    return payload


@app.get("/v1/keys")
def list_keys(
    request: Request,
    _: Any = Depends(require_keys),
) -> dict[str, Any]:
    started = time.perf_counter()
    payload = {"object": "list", "data": [_public_key(record) for record in store.list_keys()]}
    _record(request, route="/v1/keys", status=200, started=started)
    return payload


@app.delete("/v1/keys/{key_id}")
def delete_key(
    key_id: str,
    request: Request,
    _: Any = Depends(require_keys),
) -> dict[str, Any]:
    started = time.perf_counter()
    if not store.revoke_key(key_id):
        _record(request, route="/v1/keys/{id}", status=404, started=started)
        raise HTTPException(status_code=404, detail="Key not found")
    _record(request, route="/v1/keys/{id}", status=200, started=started)
    return {"id": key_id, "revoked": True}


@app.get("/v1/usage")
def usage(
    request: Request,
    _: Any = Depends(require_usage),
) -> dict[str, Any]:
    started = time.perf_counter()
    snapshot = store.usage_snapshot()
    _record(request, route="/v1/usage", status=200, started=started)
    return snapshot


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"message": exc.detail, "type": "invalid_request_error", "code": exc.status_code}},
        headers=exc.headers,
    )
