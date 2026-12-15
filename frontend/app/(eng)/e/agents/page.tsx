"use client";

import { useCallback, useEffect, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { API_PROXY_PREFIX } from "@/lib/api";

type ToolDescriptor = {
  name: string;
  description: string;
  read_only: boolean;
  requires_approval: boolean;
  impact: string;
};

type Agent = {
  id: string;
  name: string;
  description: string;
  role: string;
  model: string;
  autonomy_level: string;
  category: string;
  runtime_hints: string[];
  context_bindings: string[];
  allow_list: { tools: string[]; descriptors: ToolDescriptor[]; read_only: boolean };
  human_approval: { required_for: string[]; approver_roles: string[] };
  guardrails: { no_sql_writes: boolean; no_shell: boolean; data_residency: string };
};

type TraceStep = {
  step: number;
  agent_id: string;
  action: string;
  detail: string;
  tool?: string | null;
  status: string;
  requires_approval: boolean;
};

type InvokeResult = {
  agent_id: string;
  status: string;
  summary: string;
  handoffs: string[];
  pending_approvals: string[];
  audit_id?: string | null;
  trace: TraceStep[];
  output: Record<string, unknown>;
};

type ExportBundle = {
  agent_id: string;
  formats: Record<string, unknown>;
};

export default function AgentsPage() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [prompt, setPrompt] = useState(
    "New USD 10M FX swap with Bank X — is there limit headroom?",
  );
  const [approve, setApprove] = useState(false);
  const [dryRun, setDryRun] = useState(false);
  const [result, setResult] = useState<InvokeResult | null>(null);
  const [exported, setExported] = useState<ExportBundle | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/agents/`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as Agent[];
      setAgents(data);
      setSelectedId((prev) => prev ?? data[0]?.id ?? null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load agents");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const selected = agents.find((a) => a.id === selectedId) ?? null;

  async function invoke(orchestrate: boolean) {
    if (!selected && !orchestrate) return;
    setBusy(true);
    setExported(null);
    try {
      const path = orchestrate
        ? `${API_PROXY_PREFIX}/v1/agents/orchestrate`
        : `${API_PROXY_PREFIX}/v1/agents/${selected!.id}/invoke`;
      const res = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({
          input: prompt,
          dry_run: dryRun,
          approve_high_impact: approve,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setResult((await res.json()) as InvokeResult);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invoke failed");
    } finally {
      setBusy(false);
    }
  }

  async function doExport() {
    if (!selected) return;
    setBusy(true);
    try {
      const res = await fetch(`${API_PROXY_PREFIX}/v1/agents/${selected.id}/export`, {
        cache: "no-store",
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      setExported((await res.json()) as ExportBundle);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setBusy(false);
    }
  }

  const treasury = agents.filter((a) => a.category === "treasury");
  const engineering = agents.filter((a) => a.category === "data_engineering");

  return (
    <div className="space-y-5">
      <PageHeader
        title="Portable agents"
        description="Declarative YAML agents with MCP-style tool allow-lists, A2A orchestration, human approval for high-impact actions, and export to MCP / OpenAI tools / Google ADK / Databricks Genie / LangGraph."
      />

      {error ? (
        <p className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">
          {error}
        </p>
      ) : null}

      <div className="rounded-xl border border-foreground/10 bg-card p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="max-w-2xl">
            <p className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
              Hero orchestration
            </p>
            <p className="mt-1 text-[13px] font-medium">
              New USD 10M FX swap with Bank X — is there limit headroom?
            </p>
            <p className="mt-1 text-[12px] text-muted-foreground">
              Runs the existing A2A orchestrator across portable treasury agents (limits · liquidity ·
              market data roles). No new agents — same YAML configs, MCP allow-lists, and residency
              guardrails.
            </p>
          </div>
          <Button
            size="sm"
            disabled={busy}
            onClick={() => {
              setPrompt(
                "New USD 10M FX swap with Bank X — is there limit headroom?",
              );
              void invoke(true);
            }}
          >
            {busy ? "Running…" : "Orchestrate hero question"}
          </Button>
        </div>
        {result ? (
          <div className="mt-3 rounded-lg bg-muted/40 p-3 text-[12px] ring-1 ring-foreground/10">
            <p className="font-medium">
              {result.status} · {result.summary}
            </p>
            {result.handoffs?.length ? (
              <p className="mt-1 text-muted-foreground">
                Handoffs: {result.handoffs.join(" → ")}
              </p>
            ) : null}
            <ul className="mt-2 max-h-40 space-y-1 overflow-auto font-mono text-[11px]">
              {result.trace.map((t) => (
                <li key={`${t.step}-${t.agent_id}-${t.action}`}>
                  {t.step}. {t.agent_id} · {t.action}
                  {t.detail ? ` — ${t.detail}` : ""}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>

      <div className="grid gap-4 lg:grid-cols-[300px_1fr]">
        <aside className="space-y-4">
          <div>
            <SectionTitle>Treasury agents</SectionTitle>
            <AgentList agents={treasury} selectedId={selectedId} onSelect={setSelectedId} />
          </div>
          <div>
            <SectionTitle>Data engineering</SectionTitle>
            <AgentList agents={engineering} selectedId={selectedId} onSelect={setSelectedId} />
          </div>
        </aside>

        <section className="space-y-4 rounded-xl bg-white p-4 ring-1 ring-foreground/10 dark:bg-zinc-950">
          {selected ? (
            <>
              <div>
                <h2 className="text-lg font-semibold">{selected.name}</h2>
                <p className="mt-1 text-[12.5px] text-muted-foreground">{selected.description}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge variant="secondary">{selected.autonomy_level}</Badge>
                  <Badge variant="outline">{selected.model}</Badge>
                  {selected.runtime_hints.map((h) => (
                    <Badge key={h} variant="outline">
                      {h}
                    </Badge>
                  ))}
                </div>
              </div>

              <div>
                <SectionTitle>Role & guardrails</SectionTitle>
                <p className="whitespace-pre-wrap text-[12.5px] text-zinc-700 dark:text-zinc-300">
                  {selected.role}
                </p>
                <p className="mt-2 text-[11px] text-muted-foreground">
                  no SQL writes · no shell · residency {selected.guardrails.data_residency}
                  {selected.human_approval.required_for.length
                    ? ` · approval: ${selected.human_approval.required_for.join(", ")}`
                    : ""}
                </p>
              </div>

              <div>
                <SectionTitle>Tool allow-list</SectionTitle>
                <ul className="space-y-1.5 text-[12px]">
                  {selected.allow_list.descriptors.map((t) => (
                    <li key={t.name} className="rounded border border-zinc-100 px-2 py-1.5 dark:border-zinc-800">
                      <span className="font-mono font-medium">{t.name}</span>
                      <span className="ml-2 text-muted-foreground">{t.description}</span>
                      <div className="mt-1 flex gap-1">
                        {t.read_only ? <Badge variant="secondary">read-only</Badge> : null}
                        {t.requires_approval ? <Badge variant="destructive">approval</Badge> : null}
                        <Badge variant="outline">{t.impact}</Badge>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <SectionTitle>Sandbox</SectionTitle>
                <textarea
                  className="h-24 w-full rounded-md border border-zinc-200 bg-zinc-50 p-2 text-sm dark:border-zinc-700 dark:bg-zinc-900"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                />
                <div className="mt-2 flex flex-wrap items-center gap-3 text-[12px]">
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={dryRun}
                      onChange={(e) => setDryRun(e.target.checked)}
                    />
                    Dry-run
                  </label>
                  <label className="flex items-center gap-1.5">
                    <input
                      type="checkbox"
                      checked={approve}
                      onChange={(e) => setApprove(e.target.checked)}
                    />
                    Approve high-impact
                  </label>
                  <Button type="button" disabled={busy} onClick={() => void invoke(false)}>
                    Test agent
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={busy}
                    onClick={() => void invoke(true)}
                  >
                    Orchestrate (A2A)
                  </Button>
                  <Button type="button" variant="outline" disabled={busy} onClick={() => void doExport()}>
                    Export
                  </Button>
                </div>
              </div>

              {result ? (
                <div className="space-y-2 border-t border-zinc-100 pt-4 dark:border-zinc-800">
                  <SectionTitle>Orchestration trace</SectionTitle>
                  <p className="text-[12.5px]">{result.summary}</p>
                  <p className="text-[11px] text-muted-foreground">
                    status={result.status}
                    {result.handoffs.length ? ` · handoffs: ${result.handoffs.join(", ")}` : ""}
                    {result.pending_approvals.length
                      ? ` · pending: ${result.pending_approvals.join(", ")}`
                      : ""}
                    {result.audit_id ? ` · audit ${result.audit_id}` : ""}
                  </p>
                  <ol className="space-y-1.5 text-[12px]">
                    {result.trace.map((s) => (
                      <li
                        key={s.step}
                        className="rounded-md border border-zinc-100 px-2 py-1.5 dark:border-zinc-800"
                      >
                        <span className="font-medium">
                          {s.step}. [{s.agent_id}] {s.action}
                        </span>
                        {s.tool ? <span className="ml-1 font-mono text-muted-foreground">{s.tool}</span> : null}
                        <div className="text-muted-foreground">{s.detail}</div>
                      </li>
                    ))}
                  </ol>
                </div>
              ) : null}

              {exported ? (
                <details className="text-[11px]">
                  <summary className="cursor-pointer text-muted-foreground">
                    Portability export ({Object.keys(exported.formats).join(", ")})
                  </summary>
                  <pre className="mt-2 max-h-72 overflow-auto rounded-md bg-zinc-950 p-3 text-zinc-100">
                    {JSON.stringify(exported.formats, null, 2)}
                  </pre>
                </details>
              ) : null}
            </>
          ) : (
            <p className="text-sm text-muted-foreground">Select an agent.</p>
          )}
        </section>
      </div>
    </div>
  );
}

function AgentList({
  agents,
  selectedId,
  onSelect,
}: {
  agents: Agent[];
  selectedId: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <ul className="space-y-1.5">
      {agents.map((a) => (
        <li key={a.id}>
          <button
            type="button"
            onClick={() => onSelect(a.id)}
            className={`w-full rounded-lg px-3 py-2 text-left text-sm transition ${
              selectedId === a.id
                ? "bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
                : "bg-zinc-50 hover:bg-zinc-100 dark:bg-zinc-900 dark:hover:bg-zinc-800"
            }`}
          >
            <div className="font-medium">{a.name}</div>
            <div className="mt-0.5 text-[11px] opacity-70">{a.autonomy_level}</div>
          </button>
        </li>
      ))}
    </ul>
  );
}
