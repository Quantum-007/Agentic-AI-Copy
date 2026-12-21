import { useMemo, useState } from "react";
import { chatComplete } from "../api";
import { CodePanel } from "../components/CodePanel";
import { buildSnippets } from "../snippets";
import type { ChatCompletion, ModelRecord, Strategy } from "../types";

const STRATEGIES: Strategy[] = ["domain_auto", "cost_optimal", "latency_first", "quality_max"];

export function Playground({
  apiKey,
  models,
  onLive,
}: {
  apiKey: string;
  models: ModelRecord[];
  onLive: (live: boolean) => void;
}) {
  const [model, setModel] = useState("auto");
  const [strategy, setStrategy] = useState<Strategy>("domain_auto");
  const [prompt, setPrompt] = useState(
    "Forecast PJM LMP and RegD prices for the BGE feeder in Maryland, then recommend a charging window.",
  );
  const [snippetLang, setSnippetLang] = useState<"curl" | "python" | "typescript">("curl");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ChatCompletion | null>(null);
  const [latencyMs, setLatencyMs] = useState<number | null>(null);

  const snippets = useMemo(
    () => buildSnippets({ model, strategy, prompt, apiKey }),
    [model, strategy, prompt, apiKey],
  );

  async function run() {
    setBusy(true);
    setError(null);
    try {
      const response = await chatComplete(apiKey, { model, prompt, strategy });
      onLive(response.live);
      setResult(response.data);
      setLatencyMs(response.latencyMs);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-6 xl:grid-cols-[minmax(0,1.1fr)_minmax(0,0.9fr)]">
      <section className="min-w-0 rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-clay">Playground</p>
        <h2 className="mt-2 font-serif text-3xl">Route a completion</h2>
        <p className="mt-2 max-w-2xl text-[15px] leading-7 text-[#5b5348]">
          Send an OpenAI-compatible request. Leave the model on <span className="font-mono">auto</span> to let
          the gateway score Quantum domain models against frontier endpoints.
        </p>

        <div className="mt-6 grid gap-4 md:grid-cols-2">
          <label className="block text-sm">
            Model
            <select
              className="mt-1 w-full rounded-xl border border-rule bg-paper px-3 py-2"
              value={model}
              onChange={(event) => setModel(event.target.value)}
            >
              <option value="auto">auto · strategy router</option>
              {models.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.quantum.display_name}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm">
            Routing strategy
            <select
              className="mt-1 w-full rounded-xl border border-rule bg-paper px-3 py-2"
              value={strategy}
              onChange={(event) => setStrategy(event.target.value as Strategy)}
            >
              {STRATEGIES.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </select>
          </label>
        </div>

        <label className="mt-4 block text-sm">
          Prompt
          <textarea
            className="mt-1 min-h-[160px] w-full rounded-2xl border border-rule bg-paper px-3 py-3 leading-7"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
          />
        </label>

        <button
          type="button"
          onClick={run}
          disabled={busy}
          className="mt-4 rounded-full bg-ink px-5 py-2.5 text-sm font-medium text-paper hover:bg-[#2b261f] disabled:opacity-60"
        >
          {busy ? "Running…" : "Run completion"}
        </button>
        {error ? <p className="mt-3 text-sm text-clay">{error}</p> : null}

        {result ? (
          <div className="mt-6 rounded-2xl border border-rule bg-paper p-4">
            <div className="flex flex-wrap gap-3 font-mono text-xs text-[#5b5348]">
              <span>model {result.model}</span>
              <span>{latencyMs?.toFixed(0)} ms</span>
              <span>
                {result.usage.prompt_tokens} in / {result.usage.completion_tokens} out
              </span>
              <span>{result.quantum?.mode ?? "live"}</span>
            </div>
            <p className="mt-3 whitespace-pre-wrap text-[15px] leading-7">{result.choices[0]?.message.content}</p>
          </div>
        ) : null}
      </section>

      <section className="min-w-0">
        <div className="mb-3 flex gap-2">
          {(["curl", "python", "typescript"] as const).map((lang) => (
            <button
              key={lang}
              type="button"
              onClick={() => setSnippetLang(lang)}
              className={`rounded-full px-3 py-1 font-mono text-xs ${
                snippetLang === lang ? "bg-ink text-paper" : "border border-rule bg-white/70"
              }`}
            >
              {lang}
            </button>
          ))}
        </div>
        <CodePanel title={`${snippetLang} snippet`} code={snippets[snippetLang]} />
      </section>
    </div>
  );
}
