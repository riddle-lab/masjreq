"use client";

import { useCallback, useEffect, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { API_PROXY_PREFIX } from "@/lib/api";

type Connector = {
  id: string;
  name: string;
  category: string;
  status: string;
  description: string;
  simulated: boolean;
  vendor: string;
  capabilities: string[];
  health: string;
  last_sync_at: string | null;
  connection_config: Record<string, unknown>;
  inventory_summary: {
    existing_tool_assets?: number;
    sample?: Array<Record<string, unknown>>;
    label?: string;
  };
  message: string;
};

type SyncDiff = {
  entity_type: string;
  native_id: string;
  data360_id: string | null;
  action: string;
  summary: string;
};

type SyncResult = {
  connector_id: string;
  status: string;
  records: number;
  message: string;
  simulated: boolean;
  native_payload_sample: Record<string, unknown>;
  diff: SyncDiff[];
  started_at?: string;
  finished_at?: string;
};

export default function ConnectorsPage() {
  const [connectors, setConnectors] = useState<Connector[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [syncResult, setSyncResult] = useState<SyncResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [configDraft, setConfigDraft] = useState("");

  const load = useCallback(async () => {
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/connectors/`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as Connector[];
      setConnectors(data);
      setSelectedId((prev) => prev ?? data[0]?.id ?? null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load connectors");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const selected = connectors.find((c) => c.id === selectedId) ?? null;

  useEffect(() => {
    if (selected) {
      setConfigDraft(JSON.stringify(selected.connection_config, null, 2));
      setSyncResult(null);
    }
  }, [selected]);

  async function runSync() {
    if (!selected) return;
    setBusy(true);
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/connectors/${selected.id}/sync`, {
        method: "POST",
        headers: { Accept: "application/json" },
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as SyncResult;
      setSyncResult(data);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sync failed");
    } finally {
      setBusy(false);
    }
  }

  async function saveConfig() {
    if (!selected) return;
    setBusy(true);
    try {
      const parsed = JSON.parse(configDraft) as Record<string, unknown>;
      const res = await fetch(`${API_PROXY_PREFIX}/v1/connectors/${selected.id}/config`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ config: parsed }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Config save failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Enterprise connectors"
        description="Meet them where they are — absorb the bank’s existing Axon, IDQ, Atlan, Collibra, Alation, Cloudera, Unity Catalog and Sqoop inventory into Data360 without scrapping tools. All adapters are clearly labelled SIMULATED."
      />

      {error ? (
        <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200">
          {error}
        </p>
      ) : null}

      <p className="text-[12.5px] text-muted-foreground">
        {connectors[0]?.message ??
          "Existing-tool inventory is synced into Data360 so the bank becomes AI-ready."}
      </p>

      <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
        <aside className="space-y-2">
          <SectionTitle>Registry</SectionTitle>
          <ul className="space-y-1.5">
            {connectors.map((c) => (
              <li key={c.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(c.id)}
                  className={`w-full rounded-lg px-3 py-2 text-left text-sm transition ${
                    selectedId === c.id
                      ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                      : "bg-zinc-50 hover:bg-zinc-100 dark:bg-zinc-900 dark:hover:bg-zinc-800"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{c.name}</span>
                    <Badge
                      variant="outline"
                      className={
                        selectedId === c.id
                          ? "border-white/40 text-white dark:border-zinc-900/40 dark:text-zinc-900"
                          : undefined
                      }
                    >
                      {c.simulated ? "SIMULATED" : c.status}
                    </Badge>
                  </div>
                  <div className="mt-1 text-[11px] opacity-70">
                    {c.category} · {c.health}
                    {c.last_sync_at ? ` · synced` : " · never synced"}
                  </div>
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="space-y-4 rounded-xl bg-white p-4 ring-1 ring-foreground/10 dark:bg-zinc-950">
          {selected ? (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-semibold">{selected.name}</h2>
                  <p className="mt-1 max-w-[60ch] text-[12.5px] text-muted-foreground">
                    {selected.description}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {selected.capabilities.map((cap) => (
                      <Badge key={cap} variant="secondary">
                        {cap}
                      </Badge>
                    ))}
                  </div>
                </div>
                <Button type="button" disabled={busy} onClick={() => void runSync()}>
                  {busy ? "Working…" : "Run sync"}
                </Button>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div>
                  <SectionTitle>Connection config</SectionTitle>
                  <textarea
                    className="h-40 w-full rounded-md border border-zinc-200 bg-zinc-50 p-2 font-mono text-[11px] dark:border-zinc-700 dark:bg-zinc-900"
                    value={configDraft}
                    onChange={(e) => setConfigDraft(e.target.value)}
                  />
                  <Button
                    type="button"
                    variant="outline"
                    className="mt-2"
                    disabled={busy}
                    onClick={() => void saveConfig()}
                  >
                    Save config
                  </Button>
                </div>
                <div>
                  <SectionTitle>Existing tool inventory</SectionTitle>
                  <p className="mb-2 text-[12px] text-muted-foreground">
                    {selected.inventory_summary.label} —{" "}
                    {selected.inventory_summary.existing_tool_assets ?? 0} assets
                  </p>
                  <ul className="space-y-1 text-[12px]">
                    {(selected.inventory_summary.sample ?? []).map((row) => (
                      <li
                        key={String(row.id)}
                        className="rounded border border-zinc-100 px-2 py-1.5 dark:border-zinc-800"
                      >
                        <span className="font-medium">{String(row.name ?? row.id)}</span>
                        <span className="ml-2 text-muted-foreground">
                          {String(row.type ?? row.assetType ?? "")}
                        </span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {syncResult ? (
                <div className="space-y-3 border-t border-zinc-100 pt-4 dark:border-zinc-800">
                  <SectionTitle>Sync result / diff</SectionTitle>
                  <p className="text-[12.5px]">{syncResult.message}</p>
                  <p className="text-[11px] text-muted-foreground">
                    {syncResult.records} records · {syncResult.status}
                    {syncResult.simulated ? " · SIMULATED" : ""}
                  </p>
                  <div className="max-h-48 overflow-auto rounded-md border border-zinc-100 dark:border-zinc-800">
                    <table className="w-full text-left text-[11px]">
                      <thead className="bg-zinc-50 dark:bg-zinc-900">
                        <tr>
                          <th className="px-2 py-1.5">Action</th>
                          <th className="px-2 py-1.5">Native</th>
                          <th className="px-2 py-1.5">Data360</th>
                          <th className="px-2 py-1.5">Summary</th>
                        </tr>
                      </thead>
                      <tbody>
                        {syncResult.diff.map((d) => (
                          <tr key={`${d.native_id}-${d.action}`} className="border-t border-zinc-100 dark:border-zinc-800">
                            <td className="px-2 py-1.5">{d.action}</td>
                            <td className="px-2 py-1.5 font-mono">{d.native_id}</td>
                            <td className="px-2 py-1.5 font-mono">{d.data360_id ?? "—"}</td>
                            <td className="px-2 py-1.5">{d.summary}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                  <details className="text-[11px]">
                    <summary className="cursor-pointer text-muted-foreground">
                      Native payload sample
                    </summary>
                    <pre className="mt-2 max-h-56 overflow-auto rounded-md bg-zinc-950 p-3 text-zinc-100">
                      {JSON.stringify(syncResult.native_payload_sample, null, 2)}
                    </pre>
                  </details>
                </div>
              ) : null}
            </>
          ) : (
            <p className="text-sm text-muted-foreground">Select a connector.</p>
          )}
        </section>
      </div>
    </div>
  );
}
