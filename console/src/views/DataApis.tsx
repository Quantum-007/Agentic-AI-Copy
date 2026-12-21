import { useState } from "react";
import { fetchDrones, fetchGrid, fetchPpa } from "../api";
import { CodePanel } from "../components/CodePanel";

type Feed = "grid" | "drone" | "silicon";

export function DataApis({ apiKey, onLive }: { apiKey: string; onLive: (live: boolean) => void }) {
  const [feed, setFeed] = useState<Feed>("grid");
  const [utility, setUtility] = useState("");
  const [feederId, setFeederId] = useState("");
  const [status, setStatus] = useState("");
  const [design, setDesign] = useState("");
  const [payload, setPayload] = useState<unknown>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function load(nextFeed = feed) {
    setBusy(true);
    setError(null);
    try {
      const response =
        nextFeed === "grid"
          ? await fetchGrid(apiKey, utility || undefined, feederId || undefined)
          : nextFeed === "drone"
            ? await fetchDrones(apiKey, status || undefined)
            : await fetchPpa(apiKey, design || undefined);
      onLive(response.live);
      setPayload(response.data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Data request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-clay">Data APIs</p>
        <h2 className="mt-2 font-serif text-3xl">Physical-world feeds</h2>
        <p className="mt-2 max-w-3xl text-[15px] leading-7 text-[#5b5348]">
          Maryland PJM telemetry, turbine inspection envelopes, and RTL-to-PPA benches — the same JSON
          agents consume in production.
        </p>
        <div className="mt-5 flex flex-wrap gap-2">
          {(
            [
              ["grid", "Maryland grid"],
              ["drone", "Drone missions"],
              ["silicon", "Silicon PPA"],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => {
                setFeed(id);
                setPayload(null);
              }}
              className={`rounded-full px-4 py-2 text-sm ${feed === id ? "bg-ink text-paper" : "border border-rule bg-paper"}`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="mt-5 grid gap-3 md:grid-cols-3">
          {feed === "grid" ? (
            <>
              <select
                className="rounded-xl border border-rule bg-paper px-3 py-2"
                value={utility}
                onChange={(event) => setUtility(event.target.value)}
              >
                <option value="">All utilities</option>
                <option value="pepco-md">Pepco MD</option>
                <option value="bge">BGE</option>
                <option value="delmarva">Delmarva</option>
                <option value="potomac-edison">Potomac Edison</option>
                <option value="smeco">SMECO</option>
              </select>
              <input
                className="rounded-xl border border-rule bg-paper px-3 py-2"
                placeholder="Feeder ID, e.g. BGE-2201"
                value={feederId}
                onChange={(event) => setFeederId(event.target.value)}
              />
            </>
          ) : null}
          {feed === "drone" ? (
            <select
              className="rounded-xl border border-rule bg-paper px-3 py-2"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="">All statuses</option>
              <option value="in_flight">in_flight</option>
              <option value="inspecting">inspecting</option>
              <option value="rtb">rtb</option>
            </select>
          ) : null}
          {feed === "silicon" ? (
            <select
              className="rounded-xl border border-rule bg-paper px-3 py-2"
              value={design}
              onChange={(event) => setDesign(event.target.value)}
            >
              <option value="">All designs</option>
              <option value="riscv32i-core">riscv32i-core</option>
              <option value="fft-256-pipeline">fft-256-pipeline</option>
              <option value="aes128-iterative">aes128-iterative</option>
              <option value="noc-4x4-router">noc-4x4-router</option>
            </select>
          ) : null}
          <button
            type="button"
            onClick={() => load()}
            disabled={busy}
            className="rounded-full bg-ink px-5 py-2 text-sm text-paper disabled:opacity-60"
          >
            {busy ? "Fetching…" : "Fetch live JSON"}
          </button>
        </div>
        {error ? <p className="mt-3 text-sm text-clay">{error}</p> : null}
      </section>
      {payload ? <CodePanel title="JSON response" code={JSON.stringify(payload, null, 2)} /> : null}
    </div>
  );
}
