import { describe, expect, it } from "vitest";
import { PERSONA_CATALOG, personasForSide } from "@/lib/personas";
import { BUSINESS_NAV } from "@/lib/business-nav";
import { ENG_NAV } from "@/lib/eng-nav";

describe("Data360 foundation nav", () => {
  it("has business and engineering personas", () => {
    expect(personasForSide("business").length).toBeGreaterThan(0);
    expect(personasForSide("engineering").length).toBeGreaterThan(0);
    expect(PERSONA_CATALOG).toHaveLength(4);
  });

  it("registers business and engineering routes", () => {
    expect(BUSINESS_NAV.some((i) => i.href === "/b/ask")).toBe(true);
    expect(ENG_NAV.some((i) => i.href === "/e/knowledge")).toBe(true);
    expect(ENG_NAV.some((i) => i.href === "/e/contexts")).toBe(true);
  });
});
