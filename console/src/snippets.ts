import type { Strategy } from "./types";

export function buildSnippets(opts: {
  model: string;
  strategy: Strategy;
  prompt: string;
  apiKey: string;
}): { curl: string; python: string; typescript: string } {
  const body = {
    model: opts.model,
    messages: [{ role: "user", content: opts.prompt }],
    max_tokens: 256,
  };
  const json = JSON.stringify(body, null, 2);
  const key = opts.apiKey || "qk_live_quantum_demo_console";
  const curl = `curl http://localhost:8000/v1/chat/completions \\
  -H "Authorization: Bearer ${key}" \\
  -H "Content-Type: application/json" \\
  -H "x-quantum-strategy: ${opts.strategy}" \\
  -d '${json}'`;

  const python = `import requests

resp = requests.post(
    "http://localhost:8000/v1/chat/completions",
    headers={
        "Authorization": "Bearer ${key}",
        "x-quantum-strategy": "${opts.strategy}",
    },
    json=${json.replace(/true/g, "True").replace(/false/g, "False")},
)
print(resp.json()["choices"][0]["message"]["content"])`;

  const typescript = `const response = await fetch("http://localhost:8000/v1/chat/completions", {
  method: "POST",
  headers: {
    Authorization: "Bearer ${key}",
    "Content-Type": "application/json",
    "x-quantum-strategy": "${opts.strategy}",
  },
  body: JSON.stringify(${json}),
});
const data = await response.json();
console.log(data.choices[0].message.content);`;

  return { curl, python, typescript };
}
