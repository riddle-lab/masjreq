"use client";

import Link from "next/link";
import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ConnectorBadges } from "@/components/eng/connector-badges";

type Defect = {
  id: string;
  system?: string;
  category?: string;
  description?: string;
  affected_entities?: string[];
  use_case_id?: string | null;
};

type Landscape = {
  ready: boolean;
  defect_count: number;
  as_of?: string | null;
  systems: { id: string; files: string[] }[];
  defects: Defect[];
};

type LakeStatus = {
  layers: Record<string, { table_count: number; row_count: number }>;
  last_run?: { run_id: string; status: string; started_at: string } | null;
};

type PipelineRun = {
  run_id: string;
  status: string;
  started_at?: string;
  finished_at?: string | null;
  target?: string;
};

type QualityResponse = {
  scorecard?: { overall_score?: number };
  quarantine_sample?: unknown[];
};

type KnowledgeStatus = {
  kp_count?: number;
  approved_count?: number;
  document_count?: number;
};

type ContextSummary = {
  id: string;
  name: string;
  status: string;
  domain?: string;
};

const UC_HREF: Record<string, string> = {
  "UC-CPTY-LIMIT": "/b/counterparty-limits",
  "UC-CREDIT-DECISION": "/b/credit",
  "UC-FUNDING-LIQUIDITY": "/b/funding",
  "UC-FX-DAILY-PNL": "/b/fx-pnl",
};

export function OverviewConsole() {
  const landscape = useApiData<Landscape>("/api/v1/lakehouse/source-defects");
  const status = useApiData<LakeStatus>("/api/v1/lakehouse/status");
  const runs = useApiData<PipelineRun[]>("/api/v1/lakehouse/runs?limit=5");
  const quality = useApiData<QualityResponse>("/api/v1/lakehouse/quality");
  const knowledge = useApiData<KnowledgeStatus>("/api/v1/knowledge/status");
  const contexts = useApiData<{ contexts: ContextSummary[] }>(
    "/api/v1/contexts/?status=published",
  );

  const layers = status.data?.layers;
  const lastSucceeded = (runs.data || []).find((r) => r.status === "succeeded");
  const overall = quality.data?.scorecard?.overall_score;
  const published = contexts.data?.contexts ?? [];
  const pendingKps =
    (knowledge.data?.kp_count ?? 0) - (knowledge.data?.approved_count ?? 0);

  return (
    <div className="space-y-8">
      <PageHeader
        title="Overview"
        description="Three-part journey from messy treasury sources to governed decisions — pipeline design, governance & quality, then semantic + context engineering."
      />

      <section className="space-y-3">
        <SectionTitle>Current landscape · injected defects</SectionTitle>
        <p className="text-[12.5px] text-muted-foreground">
          {landscape.data?.systems.length ?? "—"} source systems ·{" "}
          {landscape.data?.defect_count ?? "—"} defects (as-of {landscape.data?.as_of ?? "—"})
        </p>
        <div className="grid gap-2 md:grid-cols-2">
          {(landscape.data?.defects || []).map((d) => (
            <div
              key={d.id}
              className="rounded-xl border border-foreground/10 bg-card p-3 text-[12px]"
            >
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="outline">{d.id}</Badge>
                {d.use_case_id ? (
                  <Link
                    href={UC_HREF[d.use_case_id] ?? "/b/today"}
                    className="text-[11px] text-foreground underline-offset-2 hover:underline"
                  >
                    {d.use_case_id}
                  </Link>
                ) : null}
              </div>
              <p className="mt-1.5 text-muted-foreground">{d.description}</p>
              {d.affected_entities?.length ? (
                <p className="mt-1 font-mono text-[10px] text-muted-foreground">
                  {d.affected_entities.join(" · ")}
                </p>
              ) : null}
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <SectionTitle>Part A · Data engineering & pipeline design</SectionTitle>
          <Button size="sm" variant="outline" render={<Link href="/e/pipelines" />}>
            Pipelines
          </Button>
        </div>
        <div className="grid gap-2 sm:grid-cols-4">
          {(["bronze", "silver", "gold", "quarantine"] as const).map((layer) => (
            <div
              key={layer}
              className="rounded-xl bg-muted/40 p-3 ring-1 ring-foreground/10"
            >
              <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
                {layer}
              </div>
              <div className="mt-1 text-xl font-semibold">
                {layers?.[layer]?.table_count ?? "—"}
              </div>
              <div className="text-[11px] text-muted-foreground">
                {layers?.[layer]?.row_count ?? 0} rows
              </div>
            </div>
          ))}
        </div>
        <p className="text-[12px] text-muted-foreground">
          Last succeeded run:{" "}
          <span className="font-mono text-foreground">
            {lastSucceeded?.run_id ?? status.data?.last_run?.run_id ?? "—"}
          </span>{" "}
          · status {lastSucceeded?.status ?? status.data?.last_run?.status ?? "—"}
        </p>
        <Button size="sm" variant="secondary" render={<Link href="/e/medallion" />}>
          Open medallion · Bank X trace
        </Button>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <SectionTitle>Part B · Data governance & quality</SectionTitle>
          <Button size="sm" variant="outline" render={<Link href="/e/governance" />}>
            Governance
          </Button>
        </div>
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-foreground/10 bg-card p-4">
          <div>
            <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
              Overall DQ
            </div>
            <div className="text-2xl font-semibold">
              {overall != null ? Number(overall).toFixed(4) : "—"}
            </div>
          </div>
          <div>
            <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
              Quarantine sample
            </div>
            <div className="text-2xl font-semibold">
              {quality.data?.quarantine_sample?.length ?? "—"}
            </div>
          </div>
          <div className="min-w-[200px] flex-1">
            <ConnectorBadges />
          </div>
        </div>
      </section>

      <section className="space-y-3">
        <div className="flex items-center justify-between gap-3">
          <SectionTitle>Part C · Semantic & context engineering</SectionTitle>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" render={<Link href="/e/knowledge" />}>
              Knowledge
            </Button>
            <Button
              size="sm"
              variant="outline"
              render={<Link href="/e/contexts/CTX-CPTY-LIMIT-001?step=BIND" />}
            >
              Context BIND
            </Button>
          </div>
        </div>
        <div className="grid gap-3 md:grid-cols-2">
          <div className="rounded-xl border border-foreground/10 bg-card p-4 text-[12px]">
            <p className="font-medium">Knowledge products</p>
            <p className="mt-1 text-muted-foreground">
              {knowledge.data?.approved_count ?? "—"} approved of{" "}
              {knowledge.data?.kp_count ?? "—"} · {knowledge.data?.document_count ?? "—"}{" "}
              docs · {pendingKps > 0 ? `${pendingKps} awaiting review` : "all reviewed"}
            </p>
            <Button
              size="sm"
              variant="secondary"
              className="mt-3"
              render={<Link href="/e/knowledge" />}
            >
              Review desk-limit note
            </Button>
          </div>
          <div className="rounded-xl border border-foreground/10 bg-card p-4 text-[12px]">
            <p className="font-medium">Published contexts</p>
            <ul className="mt-2 space-y-1.5">
              {published.map((c) => (
                <li key={c.id}>
                  <Link
                    href={`/e/contexts/${c.id}?step=BIND`}
                    className="font-mono text-[11px] underline-offset-2 hover:underline"
                  >
                    {c.id}
                  </Link>
                  <span className="text-muted-foreground"> — {c.name}</span>
                </li>
              ))}
              {published.length === 0 ? (
                <li className="text-muted-foreground">No published contexts yet.</li>
              ) : null}
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
