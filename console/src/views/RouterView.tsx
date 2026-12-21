import { useState } from "react";
import { routePrompt } from "../api";
import type { RouteDecision, Strategy } from "../types";

const STRATEGIES: Strategy[] = ["domain_auto", "cost_optimal", "latency_first", "quality_max"];

export function RouterView({ apiKey, onLive }: { apiKey: string; onLive: (live: boolean) => void }) {
  const [strategy, setStrategy] = useState<Strategy>("domain_auto");
  const [prompt, setPrompt] = useState(
    "Is the turbine inspection drone inside the safety envelope at Eastern Shore?",
  );
  const [decision, setDecision] = useState<RouteDecision | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true);
    setError(null);
    try {
      const response = await routePrompt(apiKey, prompt, strategy);
      onLive(response.live);
      setDecision(response.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Routing failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-clay">Model Router</p>
        <h2 className="mt-2 font-serif text-3xl">See why a model won</h2>
        <div className="mt-5 grid gap-4 lg:grid-cols-[1fr_220px_auto]">
          <textarea
            className="min-h-[110px] rounded-2xl border border-rule bg-paper px-3 py-3 leading-7"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
          />
          <select
            className="h-11 rounded-xl border border-rule bg-paper px-3"
            value={strategy}
            onChange={(event) => setStrategy(event.target.value as Strategy)}
          >
            {STRATEGIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={run}
            disabled={busy}
            className="h-11 rounded-full bg-ink px-5 text-sm text-paper disabled:opacity-60"
          >
            {busy ? "Scoring…" : "Simulate route"}
          </button>
        </div>
        {error ? <p className="mt-3 text-sm text-clay">{error}</p> : null}
      </section>

      {decision ? (
        <>
          <section className="grid gap-4 md:grid-cols-4">
            <Stat label="Selected" value={decision.selected_model} />
            <Stat label="Est. latency" value={`${decision.estimated_latency_ms} ms`} />
            <Stat label="Est. cost" value={`$${decision.estimated_cost_usd.toFixed(6)}`} />
            <Stat label="Savings vs GPT-4.1" value={`${decision.baseline.savings_pct.toFixed(1)}%`} />
          </section>
          <section className="rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
            <h3 className="font-serif text-2xl">Explanation</h3>
            <p className="mt-3 max-w-4xl text-[15px] leading-7 text-[#3f392f]">{decision.explanation}</p>
            <div className="mt-5">
              <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#7a7063]">Fallback chain</p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Chip label={decision.selected_model} primary />
                {decision.fallback_chain.map((model) => (
                  <span key={model} className="flex items-center gap-2">
                    <span className="text-[#9a8d7b]">→</span>
                    <Chip label={model} />
                  </span>
                ))}
              </div>
            </div>
          </section>
          <section className="overflow-hidden rounded-3xl border border-rule bg-white/70 shadow-card">
            <table className="w-full text-left text-sm">
              <thead className="bg-paper font-mono text-[11px] uppercase tracking-[0.14em] text-[#7a7063]">
                <tr>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Score</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">Latency</th>
                  <th className="px-4 py-3">Quality</th>
                </tr>
              </thead>
              <tbody>
                {decision.candidates.map((row) => (
                  <tr key={row.model} className="border-t border-rule">
                    <td className="px-4 py-3 font-mono text-xs">{row.model}</td>
                    <td className="px-4 py-3">{row.score.toFixed(2)}</td>
                    <td className="px-4 py-3">${row.estimated_cost_usd.toFixed(6)}</td>
                    <td className="px-4 py-3">{row.estimated_latency_ms} ms</td>
                    <td className="px-4 py-3">{row.quality_score.toFixed(3)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      ) : null}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-rule bg-white/70 p-4 shadow-card">
      <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#7a7063]">{label}</p>
      <p className="mt-2 font-serif text-xl">{value}</p>
    </div>
  );
}

function Chip({ label, primary }: { label: string; primary?: boolean }) {
  return (
    <span
      className={`rounded-full px-3 py-1 font-mono text-xs ${
        primary ? "bg-moss text-paper" : "border border-rule bg-paper"
      }`}
    >
      {label}
    </span>
  );
}
