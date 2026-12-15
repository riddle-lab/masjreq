import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { useApiData } from "@/lib/use-api";

describe("useApiData", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });

  it("loads data after a StrictMode remount (cancelled first fetch)", async () => {
    const resolvers: Array<(value: Response) => void> = [];
    const fetchMock = vi.fn(
      () =>
        new Promise<Response>((resolve) => {
          resolvers.push(resolve);
        }),
    );
    vi.stubGlobal("fetch", fetchMock);

    const first = renderHook(() => useApiData<{ ok: boolean }>("/api/v1/bi/today"));
    expect(first.result.current.mode).toBe("offline");
    expect(first.result.current.data).toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(1);

    // Simulate React StrictMode: cleanup cancels in-flight effect, then remount.
    first.unmount();

    const second = renderHook(() => useApiData<{ ok: boolean }>("/api/v1/bi/today"));
    expect(fetchMock).toHaveBeenCalledTimes(2);

    await act(async () => {
      resolvers[0]?.(
        new Response(JSON.stringify({ ok: false }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
      resolvers[1]?.(
        new Response(JSON.stringify({ ok: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    });

    await waitFor(() => {
      expect(second.result.current.mode).toBe("live");
      expect(second.result.current.data).toEqual({ ok: true });
    });

    // Cancelled first response must not win — path used same-origin proxy URL.
    const calls = fetchMock.mock.calls as unknown as Array<[string, RequestInit?]>;
    expect(calls[0]?.[0]).toContain("/d360-api/v1/bi/today");
    second.unmount();
  });
});
