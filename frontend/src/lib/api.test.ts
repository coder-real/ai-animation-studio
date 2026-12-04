import { afterEach, describe, expect, it } from "vitest";
import { buildHeaders, getApiBase, getWsUrl } from "./api";

type FakeWindow = {
  location?: { protocol: string; host: string };
  studioDesktop?: { apiBase: string; wsBase: string; apiToken?: string };
};

function setWindow(value: FakeWindow | undefined) {
  (globalThis as Record<string, unknown>).window = value;
}

afterEach(() => {
  delete (globalThis as Record<string, unknown>).window;
});

describe("API base resolution", () => {
  it("defaults to same-origin /api (web + preview proxy)", () => {
    setWindow({ location: { protocol: "https:", host: "preview.example" } });
    expect(getApiBase()).toBe("/api");
    expect(getWsUrl()).toBe("wss://preview.example/api/ws");
  });

  it("uses ws:// on plain http origins", () => {
    setWindow({ location: { protocol: "http:", host: "localhost:5173" } });
    expect(getWsUrl()).toBe("ws://localhost:5173/api/ws");
  });

  it("uses the Electron bridge with absolute loopback base and token", () => {
    setWindow({
      location: { protocol: "file:", host: "" },
      studioDesktop: {
        apiBase: "http://127.0.0.1:8756/api",
        wsBase: "ws://127.0.0.1:8756/api",
        apiToken: "tok-123",
      },
    });
    expect(getApiBase()).toBe("http://127.0.0.1:8756/api");
    expect(getWsUrl()).toBe("ws://127.0.0.1:8756/api/ws?token=tok-123");
    expect(buildHeaders()["X-Studio-Token"]).toBe("tok-123");
  });

  it("never attaches a token header in web mode", () => {
    setWindow({ location: { protocol: "https:", host: "preview.example" } });
    const headers = buildHeaders();
    expect(headers["Content-Type"]).toBe("application/json");
    expect(headers["X-Studio-Token"]).toBeUndefined();
  });
});
