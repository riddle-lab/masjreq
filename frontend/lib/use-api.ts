"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { apiGetJson, type ApiState } from "./api";

/** Poll a GET endpoint. Foundation helper without demo-mode toggle. */
export function useApiData<T>(
  path: string | null,
  refreshMs?: number,
): ApiState<T> & { reload: () => void; tick: number } {
  const [state, setState] = useState<ApiState<T>>({
    mode: "offline",
    data: null,
    error: null,
    lastUpdated: null,
  });
  const [tick, setTick] = useState(0);
  const inFlight = useRef(false);

  const reload = useCallback(() => setTick((value) => value + 1), []);

  useEffect(() => {
    if (!path) return;
    let cancelled = false;
    const run = async () => {
      if (inFlight.current) return;
      inFlight.current = true;
      try {
        const data = await apiGetJson<T>(path);
        if (cancelled) return;
        setState({ mode: "live", data, error: null, lastUpdated: new Date() });
      } catch (err) {
        if (cancelled) return;
        setState((prev) => ({
          mode: prev.data ? "stale" : "offline",
          data: prev.data,
          error: err instanceof Error ? err.message : "request failed",
          lastUpdated: prev.lastUpdated,
        }));
      } finally {
        inFlight.current = false;
      }
    };
    void run();
    if (!refreshMs) return () => {
      cancelled = true;
    };
    const id = window.setInterval(() => void run(), refreshMs);
    return () => {
      cancelled = true;
      window.clearInterval(id);
    };
  }, [path, refreshMs, tick]);

  return { ...state, reload, tick };
}
