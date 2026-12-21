import { useEffect, useState } from "react";
import { createKey, listKeys, revokeKey } from "../api";
import type { ApiKeyRow } from "../types";

const ALL_SCOPES = ["inference", "data", "usage", "keys"];

export function KeysView({
  apiKey,
  onLive,
  onUseKey,
}: {
  apiKey: string;
  onLive: (live: boolean) => void;
  onUseKey: (key: string) => void;
}) {
  const [rows, setRows] = useState<ApiKeyRow[]>([]);
  const [name, setName] = useState("playground");
  const [rpm, setRpm] = useState(120);
  const [scopes, setScopes] = useState<string[]>(["inference", "data", "usage"]);
  const [freshKey, setFreshKey] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const response = await listKeys(apiKey);
      onLive(response.live);
      setRows(response.data.data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to list keys");
    }
  }

  useEffect(() => {
    void refresh();
  }, [apiKey]);

  async function onCreate() {
    try {
      const response = await createKey(apiKey, { name, scopes, rate_limit_rpm: rpm });
      onLive(response.live);
      setFreshKey(response.data.key ?? null);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to create key");
    }
  }

  async function onRevoke(id: string) {
    try {
      await revokeKey(apiKey, id);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to revoke key");
    }
  }

  async function copyFresh() {
    if (!freshKey) return;
    await navigator.clipboard.writeText(freshKey);
  }

  return (
    <div className="space-y-6">
      <section className="rounded-3xl border border-rule bg-white/70 p-6 shadow-card">
        <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-clay">API Keys</p>
        <h2 className="mt-2 font-serif text-3xl">Issue scoped credentials</h2>
        <div className="mt-5 grid gap-3 md:grid-cols-[1fr_140px_auto]">
          <input
            className="rounded-xl border border-rule bg-paper px-3 py-2"
            value={name}
            onChange={(event) => setName(event.target.value)}
          />
          <input
            type="number"
            className="rounded-xl border border-rule bg-paper px-3 py-2"
            value={rpm}
            onChange={(event) => setRpm(Number(event.target.value))}
          />
          <button type="button" onClick={() => void onCreate()} className="rounded-full bg-ink px-5 py-2 text-sm text-paper">
            Create key
          </button>
        </div>
        <div className="mt-3 flex flex-wrap gap-3 text-sm">
          {ALL_SCOPES.map((scope) => (
            <label key={scope} className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={scopes.includes(scope)}
                onChange={(event) =>
                  setScopes((current) =>
                    event.target.checked ? [...current, scope] : current.filter((item) => item !== scope),
                  )
                }
              />
              {scope}
            </label>
          ))}
        </div>
        {freshKey ? (
          <div className="mt-4 rounded-2xl border border-moss/30 bg-[#eef3ee] p-4">
            <p className="text-sm">Copy this secret now. It will not be shown again.</p>
            <p className="mt-2 break-all font-mono text-sm">{freshKey}</p>
            <div className="mt-3 flex gap-2">
              <button type="button" onClick={() => void copyFresh()} className="rounded-full border border-rule px-3 py-1 text-sm">
                Copy
              </button>
              <button
                type="button"
                onClick={() => onUseKey(freshKey)}
                className="rounded-full bg-moss px-3 py-1 text-sm text-paper"
              >
                Use in console
              </button>
            </div>
          </div>
        ) : null}
        {error ? <p className="mt-3 text-sm text-clay">{error}</p> : null}
      </section>

      <section className="overflow-hidden rounded-3xl border border-rule bg-white/70 shadow-card">
        <table className="w-full text-left text-sm">
          <thead className="bg-paper font-mono text-[11px] uppercase tracking-[0.14em] text-[#7a7063]">
            <tr>
              <th className="px-4 py-3">Name</th>
              <th className="px-4 py-3">Prefix</th>
              <th className="px-4 py-3">Scopes</th>
              <th className="px-4 py-3">RPM</th>
              <th className="px-4 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id} className="border-t border-rule">
                <td className="px-4 py-3">{row.name}</td>
                <td className="px-4 py-3 font-mono text-xs">{row.prefix}…</td>
                <td className="px-4 py-3">{row.scopes.join(", ")}</td>
                <td className="px-4 py-3">{row.rate_limit_rpm}</td>
                <td className="px-4 py-3 text-right">
                  <button type="button" onClick={() => void onRevoke(row.id)} className="text-clay">
                    Revoke
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
