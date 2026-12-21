from __future__ import annotations

from fastapi import Header, HTTPException, Request

from app.config import get_settings
from app.store import ApiKeyRecord, store


def extract_raw_key(authorization: str | None, x_api_key: str | None) -> str | None:
    if x_api_key:
        return x_api_key.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return None


def authenticate(
    request: Request,
    required_scope: str,
    authorization: str | None,
    x_api_key: str | None,
) -> ApiKeyRecord | None:
    settings = get_settings()
    raw = extract_raw_key(authorization, x_api_key)
    record: ApiKeyRecord | None = None
    if raw:
        record = store.lookup_raw_key(raw)
        if record is None:
            raise HTTPException(status_code=401, detail="Invalid API key")
        if required_scope not in record.scopes and "admin" not in record.scopes:
            raise HTTPException(status_code=403, detail=f"API key missing scope '{required_scope}'")
    elif settings.require_auth:
        raise HTTPException(status_code=401, detail="API key required")

    bucket = record.id if record else f"anon:{request.client.host if request.client else 'unknown'}"
    rpm = record.rate_limit_rpm if record else settings.default_rate_limit_rpm
    allowed, retry_or_remaining = store.check_rate_limit(bucket, rpm)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_or_remaining)},
        )
    request.state.rate_limit_remaining = retry_or_remaining
    request.state.api_key = record
    return record


async def require_inference(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
) -> ApiKeyRecord | None:
    return authenticate(request, "inference", authorization, x_api_key)


async def require_data(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
) -> ApiKeyRecord | None:
    return authenticate(request, "data", authorization, x_api_key)


async def require_usage(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
) -> ApiKeyRecord | None:
    return authenticate(request, "usage", authorization, x_api_key)


async def require_keys(
    request: Request,
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="x-api-key"),
) -> ApiKeyRecord | None:
    return authenticate(request, "keys", authorization, x_api_key)
