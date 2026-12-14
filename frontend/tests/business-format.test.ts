import { describe, expect, it } from "vitest";
import { formatMetric, formatMoney, statusTone } from "@/components/business/format";

describe("business formatters", () => {
  it("formats utilisation ratios as percent", () => {
    expect(formatMetric("0.8234", "ratio")).toBe("82.3%");
  });

  it("formats AED money compactly", () => {
    expect(formatMoney("-1200000.00", "AED")).toContain("1.20m");
    expect(formatMoney("8827500.00", "AED")).toContain("8.83m");
  });

  it("maps refer/amber to watch tone", () => {
    expect(statusTone("amber")).toBe("watch");
    expect(statusTone("refer")).toBe("watch");
    expect(statusTone("ok")).toBe("good");
  });
});
