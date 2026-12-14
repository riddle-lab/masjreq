import { describe, expect, it } from "vitest";
import { ENG_NAV } from "@/lib/eng-nav";

describe("workstream F eng routes", () => {
  it("keeps connectors, agents and private AI nav entries", () => {
    const hrefs = ENG_NAV.map((item) => item.href);
    expect(hrefs).toContain("/e/connectors");
    expect(hrefs).toContain("/e/agents");
    expect(hrefs).toContain("/e/ai");
  });
});
