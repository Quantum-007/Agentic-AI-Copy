import { describe, expect, it } from "vitest";
import { buildSnippets } from "./snippets";

describe("buildSnippets", () => {
  it("includes the selected strategy and prompt in every language", () => {
    const snippets = buildSnippets({
      model: "auto",
      strategy: "domain_auto",
      prompt: "Forecast PJM LMP",
      apiKey: "qk_live_test",
    });
    expect(snippets.curl).toContain("x-quantum-strategy: domain_auto");
    expect(snippets.curl).toContain("Forecast PJM LMP");
    expect(snippets.python).toContain("requests.post");
    expect(snippets.typescript).toContain("x-quantum-strategy");
    expect(snippets.typescript).toContain("qk_live_test");
  });
});
