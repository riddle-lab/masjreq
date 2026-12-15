import { readFileSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";

const root = path.resolve(import.meta.dirname, "..");

describe("demo depth pages", () => {
  it("overview no longer renders the foundation placeholder", () => {
    const src = readFileSync(
      path.join(root, "app/(eng)/e/overview/page.tsx"),
      "utf8",
    );
    expect(src).toContain("OverviewConsole");
    expect(src).not.toContain("PlaceholderPage");
    expect(src).not.toContain("Foundation placeholder");
  });

  it("lineage no longer renders the foundation placeholder", () => {
    const src = readFileSync(
      path.join(root, "app/(eng)/e/lineage/page.tsx"),
      "utf8",
    );
    expect(src).toContain("LineageExplorer");
    expect(src).not.toContain("PlaceholderPage");
  });

  it("overview console loads source defects and journey parts", () => {
    const src = readFileSync(
      path.join(root, "components/eng/overview-console.tsx"),
      "utf8",
    );
    expect(src).toContain("/api/v1/lakehouse/source-defects");
    expect(src).toContain("Part A");
    expect(src).toContain("Part B");
    expect(src).toContain("Part C");
    expect(src).toContain("CTX-CPTY-LIMIT-001?step=BIND");
  });
});
