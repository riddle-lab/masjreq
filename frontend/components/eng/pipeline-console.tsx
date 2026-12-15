"use client";

import { useCallback, useMemo, useState } from "react";
import { apiPostJson, toClientApiUrl } from "@/lib/api";
import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

type PipelineDef = {
  id: string;
  name: string;
  description?: string;
  stages: { id: string; layer: string; name: string; depends_on: string[] }[];
  edges: { from: string; to: string }[];
};

type LayerStats = {
  status: string;
  tables_written: number;
  rows_in: number;
  rows_out: number;
  quarantined: number;
  dq_score?: number | null;
  duration_ms: number;
  message: string;
};

type PipelineRun = {
  run_id: string;
  target: string;
  status: string;
  started_at: string;
  finished_at?: string | null;
  layers: Record<string, LayerStats>;
  error?: string | null;
};

type ProgressEvent = {
  run_id: string;
  event: string;
  stage?: string | null;
  layer?: string | null;
  table?: string | null;
  rows_out?: number | null;
  quarantined?: number | null;
  dq_score?: number | null;
  message: string;
  ts: string;
  run?: PipelineRun | null;
};

const LAYER_ORDER = ["bronze", "silver", "gold"] as const;

export function PipelineConsole() {
  const def = useApiData<PipelineDef>("/api/v1/lakehouse/pipeline");
  const runs = useApiData<PipelineRun[]>("/api/v1/lakehouse/runs?limit=10");
  const [running, setRunning] = useState(false);
  const [events, setEvents] = useState<ProgressEvent[]>([]);
  const [activeRun, setActiveRun] = useState<PipelineRun | null>(null);
  const [error, setError] = useState<string | null>(null);

  const mermaid = useMemo(() => {
    if (!def.data?.stages?.length) return "";
    const lines = ["flowchart LR"];
    for (const stage of def.data.stages) {
      const label = `${stage.name}\\n(${stage.layer})`;
      lines.push(`  ${stage.id.replace(/\./g, "_")}["${label}"]`);
    }
    for (const edge of def.data.edges || []) {
      lines.push(
        `  ${edge.from.replace(/\./g, "_")} --> ${edge.to.replace(/\./g, "_")}`,
      );
    }
    return lines.join("\n");
  }, [def.data]);

  const startRun = useCallback(async (mode: "sync" | "stream") => {
    setRunning(true);
    setError(null);
    setEvents([]);
    setActiveRun(null);
    try {
      if (mode === "sync") {
        const res = await apiPostJson<PipelineRun>("/api/v1/lakehouse/run", {
          target: "all",
        });
        if (!res.ok) {
          setError(res.detail);
          return;
        }
        setActiveRun(res.data);
        runs.reload();
        return;
      }

      const response = await fetch(toClientApiUrl("/api/v1/lakehouse/run/stream"), {
        method: "POST",
        headers: {
          Accept: "text/event-stream",
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ target: "all" }),
      });
      if (!response.ok || !response.body) {
        setError(`stream failed: HTTP ${response.status}`);
        return;
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const chunks = buffer.split("\n\n");
        buffer = chunks.pop() || "";
        for (const chunk of chunks) {
          const dataLine = chunk
            .split("\n")
            .find((line) => line.startsWith("data: "));
          if (!dataLine) continue;
          try {
            const payload = JSON.parse(dataLine.slice(6)) as ProgressEvent;
            setEvents((prev) => [...prev, payload]);
            if (payload.run) setActiveRun(payload.run);
          } catch {
            /* ignore partial */
          }
        }
      }
      runs.reload();
    } catch (err) {
      setError(err instanceof Error ? err.message : "run failed");
    } finally {
      setRunning(false);
    }
  }, [runs]);

  return (
    <div>
      <PageHeader
        title="Pipelines"
        description="Declarative medallion DAG with live Bronze → Silver → Gold progress."
      >
        <div className="flex gap-2">
          <Button disabled={running} onClick={() => void startRun("stream")}>
            {running ? "Running…" : "Run all (live)"}
          </Button>
          <Button
            variant="outline"
            disabled={running}
            onClick={() => void startRun("sync")}
          >
            Run all
          </Button>
        </div>
      </PageHeader>

      {error ? (
        <p className="mb-4 text-sm text-destructive">{error}</p>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <section>
          <SectionTitle>Pipeline design</SectionTitle>
          <div className="rounded-xl bg-muted/40 p-4 ring-1 ring-foreground/10">
            <p className="mb-3 text-[13px] text-foreground">
              {def.data?.name || "Loading pipeline…"}
            </p>
            <p className="mb-4 text-[12px] text-muted-foreground">
              {def.data?.description}
            </p>
            <pre className="overflow-x-auto whitespace-pre-wrap font-mono text-[11px] leading-relaxed text-muted-foreground">
              {mermaid || "…"}
            </pre>
            <div className="mt-4 flex flex-wrap gap-2">
              {(def.data?.stages || []).map((stage) => (
                <Badge key={stage.id} variant="outline">
                  {stage.layer}: {stage.name}
                </Badge>
              ))}
            </div>
          </div>
        </section>

        <section>
          <SectionTitle>Live progress</SectionTitle>
          <div className="mb-4 grid grid-cols-3 gap-2">
            {LAYER_ORDER.map((layer) => {
              const stats = activeRun?.layers?.[layer];
              return (
                <div
                  key={layer}
                  className="rounded-xl bg-card p-3 ring-1 ring-foreground/10"
                >
                  <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
                    {layer}
                  </div>
                  <div className="mt-1 text-[18px] font-semibold capitalize">
                    {stats?.status || (running ? "…" : "idle")}
                  </div>
                  <div className="mt-1 text-[11px] text-muted-foreground">
                    {stats
                      ? `${stats.rows_out} rows · ${stats.tables_written} tables`
                      : "—"}
                  </div>
                  {stats?.dq_score != null ? (
                    <div className="mt-1 text-[11px]">DQ {stats.dq_score}</div>
                  ) : null}
                </div>
              );
            })}
          </div>
          <div className="max-h-[320px] overflow-auto rounded-xl bg-muted/30 p-3 ring-1 ring-foreground/10">
            {events.length === 0 ? (
              <p className="text-[12px] text-muted-foreground">
                Start a live run to stream stage events, row counts, and DQ results.
              </p>
            ) : (
              <ul className="space-y-2">
                {events.map((ev, idx) => (
                  <li key={`${ev.ts}-${idx}`} className="text-[12px]">
                    <span className="font-medium">{ev.event}</span>
                    {ev.stage ? ` · ${ev.stage}` : ""}
                    {ev.table ? ` · ${ev.table}` : ""}
                    {ev.message ? (
                      <span className="text-muted-foreground"> — {ev.message}</span>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </section>
      </div>

      <section className="mt-8">
        <SectionTitle>Run history</SectionTitle>
        <div className="overflow-x-auto rounded-xl ring-1 ring-foreground/10">
          <table className="w-full text-left text-[12px]">
            <thead className="bg-muted/50 text-muted-foreground">
              <tr>
                <th className="px-3 py-2 font-medium">Run</th>
                <th className="px-3 py-2 font-medium">Status</th>
                <th className="px-3 py-2 font-medium">Started</th>
                <th className="px-3 py-2 font-medium">Layers</th>
              </tr>
            </thead>
            <tbody>
              {(runs.data || []).map((run) => (
                <tr key={run.run_id} className="border-t border-foreground/5">
                  <td className="px-3 py-2 font-mono text-[11px]">
                    {run.run_id.slice(0, 8)}
                  </td>
                  <td className="px-3 py-2">
                    <Badge
                      variant={run.status === "succeeded" ? "secondary" : "outline"}
                    >
                      {run.status}
                    </Badge>
                  </td>
                  <td className="px-3 py-2 text-muted-foreground">{run.started_at}</td>
                  <td className="px-3 py-2 text-muted-foreground">
                    {Object.keys(run.layers || {}).join(", ") || "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
