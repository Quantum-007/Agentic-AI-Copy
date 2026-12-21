import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import App from "./App";

describe("Developer Console", () => {
  it("renders the five primary views", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new Error("offline");
      }),
    );
    render(<App />);
    expect(screen.getByText("Developer Console")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Playground/i })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Model Router/i }));
    expect(screen.getByText("See why a model won")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Data APIs/i }));
    expect(screen.getByText("Physical-world feeds")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /Usage & Latency/i }));
    expect(screen.getByText("Metered traffic")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /API Keys/i }));
    expect(screen.getByText("Issue scoped credentials")).toBeInTheDocument();
  });
});
