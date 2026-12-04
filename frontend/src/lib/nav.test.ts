import { describe, expect, it } from "vitest";
import { NAV_ITEMS, ROADMAP } from "./nav";

describe("navigation contract (blueprint §13)", () => {
  it("exposes all eight main sections", () => {
    expect(NAV_ITEMS).toHaveLength(8);
    expect(NAV_ITEMS.map((item) => item.label)).toEqual([
      "Dashboard",
      "AI Studio",
      "Projects",
      "Production Queue",
      "Accounts",
      "Credits",
      "Media Library",
      "Settings",
    ]);
  });

  it("has unique paths", () => {
    expect(new Set(NAV_ITEMS.map((item) => item.path)).size).toBe(NAV_ITEMS.length);
  });

  it("tags every not-yet-built page with its milestone", () => {
    const tagged = NAV_ITEMS.filter((item) => item.milestone !== null);
    expect(tagged.map((item) => item.label)).toEqual([
      "AI Studio",
      "Production Queue",
      "Credits",
      "Media Library",
    ]);
  });
});

describe("roadmap", () => {
  it("tracks all ten milestones with M1 complete", () => {
    expect(ROADMAP).toHaveLength(10);
    expect(ROADMAP[0]).toMatchObject({ id: "M1", status: "complete" });
    expect(ROADMAP.filter((entry) => entry.status === "next")).toHaveLength(1);
  });
});
