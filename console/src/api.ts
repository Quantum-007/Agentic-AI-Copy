import {
  DEMO_KEY,
  demoCompletion,
  demoDrones,
  demoGrid,
  demoModels,
  demoPpa,
  demoRoute,
  demoUsage,
} from "./demo";
import type {
  ApiKeyRow,
  ApiResult,
  ChatCompletion,
  ModelRecord,
  RouteDecision,
  Strategy,
  UsageSnapshot,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "";

function headers(apiKey: string, extra?: Record<string, string>): HeadersInit {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${apiKey || DEMO_KEY}`,
    ...extra,
  };
}

async function parseError(response: Response): Promise<string> {
  try {
    const body = await response.json();
    return body?.error?.message || body?.detail || response.statusText;
  } catch {
    return response.statusText;
  }
}

export async function liveFetch<T>(
  path: string,
  init: RequestInit,
  fallback: () => T,
): Promise<ApiResult<T>> {
  const started = performance.now();
  try {
    const response = await fetch(`${API_BASE}${path}`, init);
    if (!response.ok) {
      const message = await parseError(response);
      throw Object.assign(new Error(message), { http: true });
    }
    const data = (await response.json()) as T;
    return { data, live: true, latencyMs: performance.now() - started };
  } catch (error) {
    if (error instanceof Error && "http" in error) {
      throw error;
    }
    return { data: fallback(), live: false, latencyMs: performance.now() - started };
  }
}

export async function fetchHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE}/healthz`);
    return response.ok;
  } catch {
    return false;
  }
}

export function listModels(apiKey: string) {
  return liveFetch<{ object: string; data: ModelRecord[] }>(
    "/v1/models",
    { headers: headers(apiKey) },
    () => ({ object: "list", data: demoModels }),
  );
}

export function routePrompt(apiKey: string, prompt: string, strategy: Strategy) {
  return liveFetch<RouteDecision>(
    "/v1/route",
    {
      method: "POST",
      headers: headers(apiKey),
      body: JSON.stringify({ prompt, strategy }),
    },
    () => demoRoute(prompt, strategy),
  );
}

export function chatComplete(
  apiKey: string,
  payload: { model: string; prompt: string; strategy: Strategy },
) {
  return liveFetch<ChatCompletion>(
    "/v1/chat/completions",
    {
      method: "POST",
      headers: headers(apiKey, { "x-quantum-strategy": payload.strategy }),
      body: JSON.stringify({
        model: payload.model,
        messages: [{ role: "user", content: payload.prompt }],
        max_tokens: 256,
      }),
    },
    () => demoCompletion(payload.prompt, payload.model),
  );
}

export function fetchGrid(apiKey: string, utility?: string, feederId?: string) {
  const params = new URLSearchParams();
  if (utility) params.set("utility", utility);
  if (feederId) params.set("feeder_id", feederId);
  const query = params.toString() ? `?${params}` : "";
  return liveFetch<unknown>(`/v1/data/grid/maryland${query}`, { headers: headers(apiKey) }, () => demoGrid);
}

export function fetchDrones(apiKey: string, status?: string) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return liveFetch<unknown>(`/v1/data/drone/missions${query}`, { headers: headers(apiKey) }, () => demoDrones);
}

export function fetchPpa(apiKey: string, design?: string) {
  const query = design ? `?design=${encodeURIComponent(design)}` : "";
  return liveFetch<unknown>(`/v1/data/silicon/ppa${query}`, { headers: headers(apiKey) }, () => demoPpa);
}

export function fetchUsage(apiKey: string) {
  return liveFetch<UsageSnapshot>("/v1/usage", { headers: headers(apiKey) }, () => demoUsage);
}

export function listKeys(apiKey: string) {
  return liveFetch<{ data: ApiKeyRow[] }>(
    "/v1/keys",
    { headers: headers(apiKey) },
    () => ({
      data: [
        {
          id: "key_demo_console",
          name: "Console demo",
          prefix: DEMO_KEY.slice(0, 16),
          scopes: ["inference", "data", "usage", "keys", "admin"],
          rate_limit_rpm: 600,
          created_at: Date.now() / 1000,
          last_used_at: null,
          revoked: false,
        },
      ],
    }),
  );
}

export async function createKey(
  apiKey: string,
  body: { name: string; scopes: string[]; rate_limit_rpm: number },
): Promise<ApiResult<ApiKeyRow>> {
  return liveFetch<ApiKeyRow>(
    "/v1/keys",
    { method: "POST", headers: headers(apiKey), body: JSON.stringify(body) },
    () => ({
      id: "key_offline",
      name: body.name,
      prefix: "qk_live_offline",
      scopes: body.scopes,
      rate_limit_rpm: body.rate_limit_rpm,
      created_at: Date.now() / 1000,
      last_used_at: null,
      revoked: false,
      key: "qk_live_offline_demo_only",
    }),
  );
}

export async function revokeKey(apiKey: string, id: string): Promise<ApiResult<{ id: string; revoked: boolean }>> {
  return liveFetch(
    `/v1/keys/${id}`,
    { method: "DELETE", headers: headers(apiKey) },
    () => ({ id, revoked: true }),
  );
}
