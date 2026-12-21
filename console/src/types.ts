export type Strategy = "cost_optimal" | "latency_first" | "quality_max" | "domain_auto";

export type ViewId = "playground" | "router" | "data" | "usage" | "keys";

export interface ModelRecord {
  id: string;
  object: string;
  owned_by: string;
  quantum: {
    display_name: string;
    provider: string;
    kind: string;
    context_window: number;
    latency_ms: number;
    latency_p50_ms: number;
    cost_per_1m_input: number;
    cost_per_1m_output: number;
    quality_score: number;
    capabilities: string[];
    domains: string[];
  };
}

export interface RouteDecision {
  id: string;
  strategy: Strategy;
  domain: string;
  selected_model: string;
  score: number;
  estimated_cost_usd: number;
  estimated_latency_ms: number;
  estimated_tokens: { prompt: number; completion: number };
  fallback_chain: string[];
  candidates: Array<{
    model: string;
    display_name: string;
    score: number;
    estimated_cost_usd: number;
    estimated_latency_ms: number;
    quality_score: number;
  }>;
  explanation: string;
  baseline: {
    model: string;
    estimated_cost_usd: number;
    savings_pct: number;
  };
}

export interface ChatCompletion {
  id: string;
  model: string;
  choices: Array<{ message: { role: string; content: string } }>;
  usage: { prompt_tokens: number; completion_tokens: number; total_tokens: number };
  quantum?: {
    mode: string;
    strategy?: string;
    fallback_used: boolean;
    attempted_models: string[];
  };
}

export interface UsageSnapshot {
  requests: number;
  errors: number;
  tokens: { prompt: number; completion: number; total: number };
  latency_ms: { p50: number; p95: number };
  cost_usd: number;
  by_model: Array<{
    model: string;
    requests: number;
    prompt_tokens: number;
    completion_tokens: number;
    cost_usd: number;
    p50_latency_ms: number;
    p95_latency_ms: number;
  }>;
  by_route: Array<{
    route: string;
    requests: number;
    cost_usd: number;
    p50_latency_ms: number;
    p95_latency_ms: number;
  }>;
  timeseries: Array<{ ts: number; requests: number; tokens: number; cost_usd: number }>;
}

export interface ApiKeyRow {
  id: string;
  name: string;
  prefix: string;
  scopes: string[];
  rate_limit_rpm: number;
  created_at: number;
  last_used_at: number | null;
  revoked: boolean;
  key?: string;
}

export interface ApiResult<T> {
  data: T;
  live: boolean;
  latencyMs: number;
}
