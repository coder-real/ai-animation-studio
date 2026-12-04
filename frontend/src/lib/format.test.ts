import { describe, expect, it } from "vitest";
import {
  connectionStatusLabel,
  formatBytes,
  formatDate,
  integrationStatusLabel,
  timeAgo,
} from "./format";

describe("timeAgo", () => {
  it("reports recent events", () => {
    expect(timeAgo(new Date(Date.now() - 2000).toISOString())).toBe("just now");
    expect(timeAgo(new Date(Date.now() - 65_000).toISOString())).toBe("1m ago");
    expect(timeAgo(new Date(Date.now() - 3 * 3_600_000).toISOString())).toBe("3h ago");
  });
  it("passes through invalid input", () => {
    expect(timeAgo("not-a-date")).toBe("not-a-date");
  });
});

describe("formatBytes", () => {
  it("scales units", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
  });
});

describe("labels", () => {
  it("maps connection statuses", () => {
    expect(connectionStatusLabel("auth_required")).toBe("Auth required");
    expect(connectionStatusLabel("connected")).toBe("Connected");
  });
  it("maps integration statuses honestly", () => {
    expect(integrationStatusLabel("available_mock")).toBe("Mock · available");
    expect(integrationStatusLabel("unsupported")).toBe("Unsupported");
  });
  it("formats null dates as a dash", () => {
    expect(formatDate(null)).toBe("—");
  });
});
