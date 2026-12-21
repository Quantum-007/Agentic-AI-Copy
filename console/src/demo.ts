import type { ChatCompletion, ModelRecord, RouteDecision, UsageSnapshot } from "./types";

export const DEMO_KEY = "qk_live_quantum_demo_console";

export const demoModels: ModelRecord[] = [
  model("quantum-core-70b", "Quantum Core 70B", "quantum", "foundation", 128000, 420, 0.8, 2.4, 0.91, ["chat", "reasoning", "code"], ["general"]),
  model("quantum-grid-13b", "Quantum Grid 13B", "quantum", "domain", 32768, 180, 0.25, 0.75, 0.88, ["chat", "forecasting"], ["grid", "energy"]),
  model("quantum-aero-8b", "Quantum Aero 8B", "quantum", "domain", 16384, 140, 0.18, 0.54, 0.84, ["chat", "telemetry"], ["drone"]),
  model("quantum-silicon-34b", "Quantum Silicon 34B", "quantum", "domain", 65536, 310, 0.55, 1.65, 0.9, ["chat", "eda"], ["silicon"]),
  model("openai/gpt-4.1", "GPT-4.1", "openai", "frontier", 1047576, 780, 2, 8, 0.96, ["chat", "reasoning"], ["general"]),
];

function model(
  id: string,
  display_name: string,
  provider: string,
  kind: string,
  context_window: number,
  latency_ms: number,
  cost_in: number,
  cost_out: number,
  quality: number,
  capabilities: string[],
  domains: string[],
): ModelRecord {
  return {
    id,
    object: "model",
    owned_by: provider,
    quantum: {
      display_name,
      provider,
      kind,
      context_window,
      latency_ms,
      latency_p50_ms: latency_ms,
      cost_per_1m_input: cost_in,
      cost_per_1m_output: cost_out,
      quality_score: quality,
      capabilities,
      domains,
    },
  };
}

export const demoGrid = {
  object: "grid.snapshot",
  region: "maryland",
  iso: "PJM",
  as_of: "2026-12-21T03:00:00Z",
  utilities: [
    {
      id: "pepco-md",
      name: "Pepco Maryland",
      zone: "PEPCO",
      feeders: [{ id: "PEP-1042", substation: "Takoma", kv: 13.2, load_mw: 3.41, status: "normal" }],
      pjm: {
        node: "PEPCO_RESID_AGG",
        lmp_usd_per_mwh: { energy: 34.2, congestion: 1.1, loss: 0.8, total: 36.1 },
        regd: { capability_usd_per_mwh: 14.2, performance_usd_per_mwh: 1.1, mileage_ratio: 2.8 },
      },
    },
    {
      id: "bge",
      name: "Baltimore Gas and Electric",
      zone: "BGE",
      feeders: [{ id: "BGE-2201", substation: "Westport", kv: 13.8, load_mw: 5.02, status: "watch" }],
      pjm: {
        node: "BGE_RESID_AGG",
        lmp_usd_per_mwh: { energy: 36.8, congestion: 2.4, loss: 0.9, total: 40.1 },
        regd: { capability_usd_per_mwh: 16.0, performance_usd_per_mwh: 1.4, mileage_ratio: 3.1 },
      },
    },
  ],
};

export const demoDrones = {
  object: "drone.mission_feed",
  as_of: "2026-12-21T03:00:00Z",
  missions: [
    {
      id: "msn-eshore-014",
      site: "Eastern Shore Wind Farm",
      turbine_id: "T-14",
      status: "in_flight",
      telemetry: { wind_mps: 7.2, battery_pct: 71.4, blade_clearance_m: 11.2 },
      safety_envelope: { state: "nominal", limits: { max_wind_mps: 12, min_battery_pct: 35, min_blade_clearance_m: 9 } },
    },
  ],
};

export const demoPpa = {
  object: "silicon.ppa_benchmark",
  node: "nangate45",
  flow: "rtl-to-ppa",
  benchmarks: [
    {
      design: "riscv32i-core",
      rtl: "rv32i_core.sv",
      baseline: { power_mw: 42.8, performance_mhz: 712, area_um2: 186400 },
      optimized: { power_mw: 36.1, performance_mhz: 768, area_um2: 191250 },
      delta: { power_pct: -15.65, performance_pct: 7.87, area_pct: 2.6 },
    },
  ],
};

export function demoRoute(prompt: string, strategy: string): RouteDecision {
  const domain = /pjm|lmp|feeder|maryland/i.test(prompt)
    ? "grid"
    : /drone|turbine|envelope/i.test(prompt)
      ? "drone"
      : /rtl|ppa|verilog/i.test(prompt)
        ? "silicon"
        : "general";
  const selected =
    strategy === "cost_optimal" || strategy === "latency_first"
      ? "quantum-aero-8b"
      : strategy === "quality_max"
        ? "openai/gpt-4.1"
        : domain === "grid"
          ? "quantum-grid-13b"
          : domain === "drone"
            ? "quantum-aero-8b"
            : domain === "silicon"
              ? "quantum-silicon-34b"
              : "quantum-core-70b";
  return {
    id: "route_demo",
    strategy: strategy as RouteDecision["strategy"],
    domain,
    selected_model: selected,
    score: 91.2,
    estimated_cost_usd: 0.00042,
    estimated_latency_ms: 180,
    estimated_tokens: { prompt: 24, completion: 256 },
    fallback_chain: ["quantum-core-70b", "meta/llama-3.3-70b"],
    candidates: demoModels.map((item, index) => ({
      model: item.id,
      display_name: item.quantum.display_name,
      score: 90 - index,
      estimated_cost_usd: 0.0004 + index * 0.0002,
      estimated_latency_ms: item.quantum.latency_ms,
      quality_score: item.quantum.quality_score,
    })),
    explanation: `Offline demo: ${strategy} selected ${selected} for a ${domain} prompt.`,
    baseline: { model: "openai/gpt-4.1", estimated_cost_usd: 0.0024, savings_pct: 82.5 },
  };
}

export function demoCompletion(prompt: string, model: string): ChatCompletion {
  return {
    id: "chatcmpl_demo",
    model: model === "auto" ? "quantum-core-70b" : model,
    choices: [
      {
        message: {
          role: "assistant",
          content: `[offline demo] Quantum Infra received: ${prompt.slice(0, 180)}`,
        },
      },
    ],
    usage: { prompt_tokens: 18, completion_tokens: 42, total_tokens: 60 },
    quantum: { mode: "demo", strategy: "domain_auto", fallback_used: false, attempted_models: [model] },
  };
}

export const demoUsage: UsageSnapshot = {
  requests: 18,
  errors: 0,
  tokens: { prompt: 420, completion: 960, total: 1380 },
  latency_ms: { p50: 46.2, p95: 88.4 },
  cost_usd: 0.0042,
  by_model: [
    {
      model: "quantum-grid-13b",
      requests: 7,
      prompt_tokens: 180,
      completion_tokens: 410,
      cost_usd: 0.0004,
      p50_latency_ms: 38,
      p95_latency_ms: 61,
    },
    {
      model: "quantum-core-70b",
      requests: 5,
      prompt_tokens: 140,
      completion_tokens: 320,
      cost_usd: 0.0009,
      p50_latency_ms: 52,
      p95_latency_ms: 90,
    },
  ],
  by_route: [
    { route: "/v1/chat/completions", requests: 8, cost_usd: 0.0013, p50_latency_ms: 49, p95_latency_ms: 86 },
    { route: "/v1/route", requests: 6, cost_usd: 0.0002, p50_latency_ms: 12, p95_latency_ms: 21 },
  ],
  timeseries: [
    { ts: 1734746400, requests: 4, tokens: 220, cost_usd: 0.0006 },
    { ts: 1734746460, requests: 7, tokens: 510, cost_usd: 0.0015 },
    { ts: 1734746520, requests: 7, tokens: 650, cost_usd: 0.0021 },
  ],
};
