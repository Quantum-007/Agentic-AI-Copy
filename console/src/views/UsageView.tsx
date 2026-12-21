import { useEffect, useState } from "react";
import { fetchUsage } from "../api";
import type { UsageSnapshot } from "../types";

export function UsageView({ apiKey, onLive }: { apiKey: string; onLive: (live: boolean) => void }) {
  const [usage, setUsage] = useState<UsageSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const response = await fetchUsage(apiKey);
      onLive(response.live);
      setUsage(response.data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load usage");
    }
  }

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => void refresh(), 4000);
    return () => window.clearInterval(timer);
  }, [apiKey]);

  const maxRequests = Math.max(1, ...(usage?.timeseries.map((point) => point.requests) ?? [1]));

  return (
    <div className="space-y-6">
      <section className="flex items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-clay">Usage & Latency</p>
          <h2 className="mt-2 font-serif text-3xl">Metered traffic</h2>
        </div>
        <button type="button" onClick={() => void refresh()} className="rounded-full border border-rule px-4 py-2 text-sm">
          Refresh
        </button>
      </section>
      {error ? <p className="text-sm text-clay">{error}</p> : null}
      {usage ? (
        <>
          <section className="grid gap-4 md:grid-cols-4">
            <Card label="Requests" value={String(usage.requests)} />
            <Card label="Tokens" value={usage.tokens.total.toLocaleString()} />
            <Card label="Cost" value={`$${usage.cost_usd.toFixed(6)}`} />
            <Card label="p50 / p95" value={`${usage.latency_ms.p50} / ${usage.latency_ms.p95} ms`} />
          </section>
          <section className="rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
            <h3 className="font-serif text-2xl">Requests over time</h3>
            <div className="mt-6 flex h-40 items-end gap-2">
              {(usage.timeseries.length ? usage.timeseries : [{ ts: 0, requests: 0, tokens: 0, cost_usd: 0 }]).map(
                (point) => {
                  const heightPx = Math.max(8, Math.round((point.requests / maxRequests) * 148));
                  return (
                    <div key={point.ts} className="flex min-w-0 flex-1 flex-col items-center justify-end gap-2">
                      <div
                        className="w-full max-w-[48px] rounded-t-md bg-clay"
                        style={{ height: `${heightPx}px` }}
                        title={`${point.requests} requests`}
                      />
                      <span className="font-mono text-[10px] text-[#7a7063]">{point.requests}</span>
                    </div>
                  );
                },
              )}
            </div>
          </section>
          <section className="overflow-hidden rounded-3xl border border-rule bg-white/70 shadow-card">
            <table className="w-full text-left text-sm">
              <thead className="bg-paper font-mono text-[11px] uppercase tracking-[0.14em] text-[#7a7063]">
                <tr>
                  <th className="px-4 py-3">Model</th>
                  <th className="px-4 py-3">Requests</th>
                  <th className="px-4 py-3">Tokens</th>
                  <th className="px-4 py-3">Cost</th>
                  <th className="px-4 py-3">p50</th>
                  <th className="px-4 py-3">p95</th>
                </tr>
              </thead>
              <tbody>
                {usage.by_model.map((row) => (
                  <tr key={row.model} className="border-t border-rule">
                    <td className="px-4 py-3 font-mono text-xs">{row.model}</td>
                    <td className="px-4 py-3">{row.requests}</td>
                    <td className="px-4 py-3">{row.prompt_tokens + row.completion_tokens}</td>
                    <td className="px-4 py-3">${row.cost_usd.toFixed(6)}</td>
                    <td className="px-4 py-3">{row.p50_latency_ms} ms</td>
                    <td className="px-4 py-3">{row.p95_latency_ms} ms</td>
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

function Card({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-2xl border border-rule bg-white/70 p-4 shadow-card">
      <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#7a7063]">{label}</p>
      <p className="mt-2 font-serif text-2xl">{value}</p>
    </div>
  );
}
