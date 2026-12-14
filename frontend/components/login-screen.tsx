"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { API_PROXY_PREFIX } from "@/lib/api";
import { PERSONA_CATALOG, type ExperienceSide } from "@/lib/personas";
import { cn } from "@/lib/utils";

type ApiPersona = {
  id: string;
  label: string;
  display_name: string;
  side: ExperienceSide;
  landing: string;
};

export function LoginScreen() {
  const router = useRouter();
  const [personas, setPersonas] = useState<ApiPersona[]>([]);
  const [side, setSide] = useState<ExperienceSide>("business");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_PROXY_PREFIX}/v1/auth/demo-personas`, { cache: "no-store" })
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const list = (data.personas ?? data) as ApiPersona[];
        setPersonas(Array.isArray(list) ? list : []);
      })
      .catch(() => {
        setPersonas(
          PERSONA_CATALOG.map((p) => ({
            id: p.persona,
            label: p.label,
            display_name: p.displayName,
            side: p.side,
            landing: p.landing,
          })),
        );
      });
  }, []);

  const visible = personas.filter((p) => p.side === side);

  async function enter(persona: ApiPersona) {
    setPending(true);
    setError(null);
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ persona: persona.id }),
      });
      if (!res.ok) throw new Error(`Login failed (${res.status})`);
      const data = await res.json();
      document.cookie = `d360_session=${data.token}; path=/; SameSite=Lax`;
      router.push(data.landing || persona.landing);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
      // Still allow offline navigation into the shell for foundation demos.
      router.push(persona.landing);
    } finally {
      setPending(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center gap-6 px-6">
      <div>
        <p className="text-sm uppercase tracking-[0.2em] text-zinc-500">Data360 demo</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">Choose a persona</h1>
        <p className="mt-2 text-zinc-600 dark:text-zinc-300">
          Business users see BI and context chat. Engineers see pipelines, governance, KPs, and contexts.
        </p>
      </div>
      <div className="flex gap-2">
        {(["business", "engineering"] as ExperienceSide[]).map((value) => (
          <button
            key={value}
            type="button"
            onClick={() => setSide(value)}
            className={cn(
              "rounded-md px-3 py-1.5 text-sm capitalize",
              side === value
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                : "border border-zinc-300 dark:border-zinc-700",
            )}
          >
            {value}
          </button>
        ))}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {visible.map((persona) => (
          <button
            key={persona.id}
            type="button"
            disabled={pending}
            onClick={() => enter(persona)}
            className="rounded-lg border border-zinc-200 bg-white p-4 text-left hover:border-zinc-400 dark:border-zinc-800 dark:bg-zinc-900"
          >
            <div className="font-medium">{persona.display_name}</div>
            <div className="text-sm text-zinc-500">{persona.label}</div>
          </button>
        ))}
      </div>
      {error ? <p className="text-sm text-amber-700">{error} — opening shell offline.</p> : null}
      <Link href="/home" className="text-sm text-zinc-500 hover:underline">
        ← Back to landing
      </Link>
    </main>
  );
}
