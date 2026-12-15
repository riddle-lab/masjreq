/** Fetch helpers for the Data360 API. */

export const API_BASE: string =
  process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

/** Same-origin proxy path (see next.config rewrites). */
export const API_PROXY_PREFIX = "/d360-api";

export type ApiMode = "live" | "stale" | "offline" | "demo";

export interface ApiState<T> {
  mode: ApiMode;
  data: T | null;
  error: string | null;
  lastUpdated: Date | null;
}

const DEFAULT_TIMEOUT_MS = 15_000;

/**
 * Map backend paths onto the Next.js same-origin rewrite.
 * Avoids cross-origin browser calls to :8000 (CORS / localhost vs 127.0.0.1).
 */
export function toClientApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  if (path.startsWith(API_PROXY_PREFIX)) return path;
  if (path.startsWith("/api/")) return `${API_PROXY_PREFIX}${path.slice("/api".length)}`;
  if (path.startsWith("/v1/")) return `${API_PROXY_PREFIX}${path}`;
  return path.startsWith("/") ? `${API_PROXY_PREFIX}${path}` : `${API_PROXY_PREFIX}/${path}`;
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs: number,
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
}

export async function apiGetJson<T>(path: string): Promise<T> {
  const res = await fetchWithTimeout(
    toClientApiUrl(path),
    { headers: { Accept: "application/json" }, cache: "no-store" },
    DEFAULT_TIMEOUT_MS,
  );
  if (!res.ok) {
    throw new Error(`GET ${path} failed: HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export type PostResult<T> =
  | { ok: true; status: number; data: T }
  | { ok: false; status: number; detail: string };

export async function apiPostJson<T>(
  path: string,
  body: unknown,
): Promise<PostResult<T>> {
  return apiSendJson<T>("POST", path, body);
}

/** Additive helper for Workstream D context draft updates. */
export async function apiPatchJson<T>(
  path: string,
  body: unknown,
): Promise<PostResult<T>> {
  return apiSendJson<T>("PATCH", path, body);
}

async function apiSendJson<T>(
  method: "POST" | "PATCH" | "PUT",
  path: string,
  body: unknown,
): Promise<PostResult<T>> {
  let res: Response;
  try {
    res = await fetchWithTimeout(
      toClientApiUrl(path),
      {
        method,
        headers: { Accept: "application/json", "Content-Type": "application/json" },
        body: JSON.stringify(body),
        cache: "no-store",
      },
      DEFAULT_TIMEOUT_MS,
    );
  } catch (err) {
    return { ok: false, status: 0, detail: err instanceof Error ? err.message : "network error" };
  }
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const payload = (await res.json()) as { detail?: string };
      if (payload.detail) detail = payload.detail;
    } catch {
      /* ignore */
    }
    return { ok: false, status: res.status, detail };
  }
  return { ok: true, status: res.status, data: (await res.json()) as T };
}
