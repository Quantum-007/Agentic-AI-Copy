from __future__ import annotations

import hashlib
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Any

from app.config import get_settings


def hash_secret(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class ApiKeyRecord:
    id: str
    name: str
    prefix: str
    secret_hash: str
    scopes: list[str]
    rate_limit_rpm: int
    created_at: float
    revoked: bool = False
    last_used_at: float | None = None


@dataclass
class UsageEvent:
    ts: float
    request_id: str
    route: str
    model: str | None
    strategy: str | None
    status: int
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    key_id: str | None
    fallback_used: bool = False


@dataclass
class Store:
    keys: dict[str, ApiKeyRecord] = field(default_factory=dict)
    keys_by_hash: dict[str, str] = field(default_factory=dict)
    usage: list[UsageEvent] = field(default_factory=list)
    windows: dict[str, deque[float]] = field(default_factory=lambda: defaultdict(deque))
    lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        with self.lock:
            self.keys.clear()
            self.keys_by_hash.clear()
            self.usage.clear()
            self.windows.clear()
            self._seed_demo_key_unlocked()

    def _seed_demo_key_unlocked(self) -> None:
        settings = get_settings()
        raw = settings.demo_api_key
        record = ApiKeyRecord(
            id="key_demo_console",
            name="Console demo",
            prefix=raw[:16],
            secret_hash=hash_secret(raw),
            scopes=["inference", "data", "usage", "keys", "admin"],
            rate_limit_rpm=600,
            created_at=time.time(),
        )
        self.keys[record.id] = record
        self.keys_by_hash[record.secret_hash] = record.id

    def create_key(self, name: str, scopes: list[str], rate_limit_rpm: int) -> tuple[ApiKeyRecord, str]:
        raw = "qk_live_" + secrets.token_urlsafe(24)
        record = ApiKeyRecord(
            id="key_" + uuid.uuid4().hex[:12],
            name=name,
            prefix=raw[:16],
            secret_hash=hash_secret(raw),
            scopes=list(scopes),
            rate_limit_rpm=rate_limit_rpm,
            created_at=time.time(),
        )
        with self.lock:
            self.keys[record.id] = record
            self.keys_by_hash[record.secret_hash] = record.id
        return record, raw

    def list_keys(self) -> list[ApiKeyRecord]:
        with self.lock:
            return [record for record in self.keys.values() if not record.revoked]

    def get_key(self, key_id: str) -> ApiKeyRecord | None:
        with self.lock:
            return self.keys.get(key_id)

    def revoke_key(self, key_id: str) -> bool:
        with self.lock:
            record = self.keys.get(key_id)
            if record is None or record.revoked:
                return False
            record.revoked = True
            self.keys_by_hash.pop(record.secret_hash, None)
            return True

    def lookup_raw_key(self, raw: str) -> ApiKeyRecord | None:
        digest = hash_secret(raw)
        with self.lock:
            key_id = self.keys_by_hash.get(digest)
            if not key_id:
                return None
            record = self.keys.get(key_id)
            if record is None or record.revoked:
                return None
            record.last_used_at = time.time()
            return record

    def check_rate_limit(self, bucket: str, rpm: int) -> tuple[bool, int]:
        now = time.time()
        window_start = now - 60.0
        with self.lock:
            stamps = self.windows[bucket]
            while stamps and stamps[0] < window_start:
                stamps.popleft()
            remaining = max(0, rpm - len(stamps))
            if len(stamps) >= rpm:
                retry_after = max(1, int(60 - (now - stamps[0])))
                return False, retry_after
            stamps.append(now)
            return True, remaining - 1

    def record_usage(self, event: UsageEvent) -> None:
        with self.lock:
            self.usage.append(event)

    def usage_snapshot(self) -> dict[str, Any]:
        with self.lock:
            events = list(self.usage)

        latencies = sorted(event.latency_ms for event in events)
        prompt_tokens = sum(event.prompt_tokens for event in events)
        completion_tokens = sum(event.completion_tokens for event in events)
        cost = round(sum(event.cost_usd for event in events), 8)

        def percentile(values: list[float], pct: float) -> float:
            if not values:
                return 0.0
            if len(values) == 1:
                return round(values[0], 2)
            rank = (len(values) - 1) * pct
            low = int(rank)
            high = min(low + 1, len(values) - 1)
            weight = rank - low
            return round(values[low] * (1 - weight) + values[high] * weight, 2)

        by_model: dict[str, dict[str, Any]] = {}
        by_route: dict[str, dict[str, Any]] = {}
        for event in events:
            if event.model:
                bucket = by_model.setdefault(
                    event.model,
                    {
                        "model": event.model,
                        "requests": 0,
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "cost_usd": 0.0,
                        "latencies": [],
                    },
                )
                bucket["requests"] += 1
                bucket["prompt_tokens"] += event.prompt_tokens
                bucket["completion_tokens"] += event.completion_tokens
                bucket["cost_usd"] += event.cost_usd
                bucket["latencies"].append(event.latency_ms)
            route_bucket = by_route.setdefault(
                event.route,
                {"route": event.route, "requests": 0, "cost_usd": 0.0, "latencies": []},
            )
            route_bucket["requests"] += 1
            route_bucket["cost_usd"] += event.cost_usd
            route_bucket["latencies"].append(event.latency_ms)

        def finalize(bucket: dict[str, Any]) -> dict[str, Any]:
            values = sorted(bucket.pop("latencies"))
            bucket["cost_usd"] = round(bucket["cost_usd"], 8)
            bucket["p50_latency_ms"] = percentile(values, 0.50)
            bucket["p95_latency_ms"] = percentile(values, 0.95)
            return bucket

        timeseries_map: dict[int, dict[str, Any]] = {}
        for event in events:
            minute = int(event.ts // 60) * 60
            point = timeseries_map.setdefault(
                minute,
                {"ts": minute, "requests": 0, "tokens": 0, "cost_usd": 0.0},
            )
            point["requests"] += 1
            point["tokens"] += event.prompt_tokens + event.completion_tokens
            point["cost_usd"] += event.cost_usd

        timeseries = []
        for minute in sorted(timeseries_map):
            point = timeseries_map[minute]
            point["cost_usd"] = round(point["cost_usd"], 8)
            timeseries.append(point)

        return {
            "requests": len(events),
            "errors": sum(1 for event in events if event.status >= 400),
            "tokens": {
                "prompt": prompt_tokens,
                "completion": completion_tokens,
                "total": prompt_tokens + completion_tokens,
            },
            "latency_ms": {
                "p50": percentile(latencies, 0.50),
                "p95": percentile(latencies, 0.95),
            },
            "cost_usd": cost,
            "by_model": [finalize(bucket) for bucket in by_model.values()],
            "by_route": [finalize(bucket) for bucket in by_route.values()],
            "timeseries": timeseries,
        }


store = Store()
store.reset()
