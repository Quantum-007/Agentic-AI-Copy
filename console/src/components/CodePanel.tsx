import { useState } from "react";

export function CodePanel({ title, code }: { title: string; code: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1200);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="min-w-0 overflow-hidden rounded-2xl border border-[#2a261f] bg-panel text-[#f3ece1] shadow-card">
      <div className="flex items-center justify-between border-b border-white/10 px-4 py-2">
        <span className="font-mono text-xs uppercase tracking-[0.16em] text-[#cbbba4]">{title}</span>
        <button
          type="button"
          onClick={copy}
          className="rounded-full border border-white/15 px-3 py-1 font-mono text-[11px] text-[#f3ece1] hover:bg-white/10"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="code-scroll max-h-[420px] overflow-auto p-4 font-mono text-[12.5px] leading-6">{code}</pre>
    </div>
  );
}
