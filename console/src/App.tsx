import { useEffect, useState } from "react";
import { fetchHealth, listModels } from "./api";
import { DEMO_KEY } from "./demo";
import type { ModelRecord, ViewId } from "./types";
import { DataApis } from "./views/DataApis";
import { KeysView } from "./views/KeysView";
import { Playground } from "./views/Playground";
import { RouterView } from "./views/RouterView";
import { UsageView } from "./views/UsageView";

const NAV: Array<{ id: ViewId; label: string; hint: string }> = [
  { id: "playground", label: "Playground", hint: "Chat completions" },
  { id: "router", label: "Model Router", hint: "Scoring & fallback" },
  { id: "data", label: "Data APIs", hint: "Grid, drone, silicon" },
  { id: "usage", label: "Usage & Latency", hint: "Tokens and p95" },
  { id: "keys", label: "API Keys", hint: "Issue & revoke" },
];

export default function App() {
  const [view, setView] = useState<ViewId>("playground");
  const [apiKey, setApiKey] = useState(DEMO_KEY);
  const [models, setModels] = useState<ModelRecord[]>([]);
  const [live, setLive] = useState(false);
  const [healthy, setHealthy] = useState(false);

  useEffect(() => {
    void fetchHealth().then(setHealthy);
    void listModels(apiKey).then((response) => {
      setModels(response.data.data);
      setLive(response.live);
    });
  }, [apiKey]);

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <aside className="border-b border-rule bg-[#f3ecdf] px-5 py-6 lg:border-b-0 lg:border-r">
        <p className="font-mono text-[11px] uppercase tracking-[0.22em] text-clay">Quantum Infra</p>
        <h1 className="mt-2 font-serif text-3xl leading-tight">Developer Console</h1>
        <p className="mt-3 text-sm leading-6 text-[#5b5348]">
          Inference, routing, and physical-world data for agents that operate in the real world.
        </p>
        <nav className="mt-8 space-y-1">
          {NAV.map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setView(item.id)}
              className={`block w-full rounded-2xl px-3 py-3 text-left ${
                view === item.id ? "bg-ink text-paper" : "hover:bg-white/70"
              }`}
            >
              <div className="text-sm font-medium">{item.label}</div>
              <div className={`text-xs ${view === item.id ? "text-[#d9cbb8]" : "text-[#7a7063]"}`}>{item.hint}</div>
            </button>
          ))}
        </nav>
      </aside>

      <main className="min-w-0 px-5 py-6 lg:px-10 lg:py-8">
        <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#7a7063]">Gateway</p>
            <p className="mt-1 text-sm text-[#5b5348]">OpenAI-compatible · hashed keys · live metering</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <span
              className={`rounded-full px-3 py-1 font-mono text-[11px] ${
                healthy && live ? "bg-moss text-paper" : "bg-[#eadfce] text-[#5b5348]"
              }`}
            >
              {healthy && live ? "live backend" : "offline demo"}
            </span>
            <input
              className="w-[280px] rounded-full border border-rule bg-white/80 px-4 py-2 font-mono text-xs"
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              aria-label="API key"
            />
          </div>
        </header>

        {view === "playground" ? <Playground apiKey={apiKey} models={models} onLive={setLive} /> : null}
        {view === "router" ? <RouterView apiKey={apiKey} onLive={setLive} /> : null}
        {view === "data" ? <DataApis apiKey={apiKey} onLive={setLive} /> : null}
        {view === "usage" ? <UsageView apiKey={apiKey} onLive={setLive} /> : null}
        {view === "keys" ? <KeysView apiKey={apiKey} onLive={setLive} onUseKey={setApiKey} /> : null}
      </main>
    </div>
  );
}
