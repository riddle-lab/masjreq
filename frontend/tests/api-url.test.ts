import { describe, expect, it } from "vitest";
import { toClientApiUrl } from "@/lib/api";

describe("toClientApiUrl", () => {
  it("rewrites /api/v1 paths onto the same-origin proxy", () => {
    expect(toClientApiUrl("/api/v1/bi/today")).toBe("/d360-api/v1/bi/today");
    expect(toClientApiUrl("/api/v1/lakehouse/status")).toBe("/d360-api/v1/lakehouse/status");
  });

  it("accepts /v1 and already-proxied paths", () => {
    expect(toClientApiUrl("/v1/auth/login")).toBe("/d360-api/v1/auth/login");
    expect(toClientApiUrl("/d360-api/v1/health")).toBe("/d360-api/v1/health");
  });

  it("leaves absolute URLs unchanged", () => {
    expect(toClientApiUrl("http://localhost:8000/api/v1/health")).toBe(
      "http://localhost:8000/api/v1/health",
    );
  });
});
