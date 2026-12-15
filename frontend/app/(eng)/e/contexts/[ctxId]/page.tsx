"use client";

import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { apiPostJson } from "@/lib/api";
import { useApiData } from "@/lib/use-api";

type Ctx = {
  id: string;
  name: string;
  status: string;
  version: string;
  domain: string;
  description: string;
  purpose: string;
  owner: string;
  steward: string;
  impact_flag?: string | null;
  intents: { id: string; name: string; description: string; keywords: string[] }[];
  kp_refs: { id: string; version: string }[];
  dp_refs: { id: string; version: string }[];
  bindings: {
    id: string;
    term: string;
    binding_type: string;
    kp_id: string;
    dp_id?: string | null;
    attributes: string[];
    formula_id?: string | null;
    confidence: string;
  }[];
  formulas: {
    id: string;
    name: string;
    expression: string;
    preview?: string | null;
    business_expression?: string | null;
  }[];
};

type GraphView = {
  context_id: string;
  nodes: { id: string; kind: string; label: string }[];
  edges: { source: string; target: string; relation: string }[];
};

type Validation = { ok: boolean; errors: string[]; warnings: string[] };

const STEPS = ["DEFINE", "SELECT", "BIND", "DERIVE", "VALIDATE", "REVIEW", "PUBLISH"] as const;

function initialStep(raw: string | null): (typeof STEPS)[number] {
  if (raw && (STEPS as readonly string[]).includes(raw)) {
    return raw as (typeof STEPS)[number];
  }
  return "REVIEW";
}

export default function ContextDetailPage() {
  const params = useParams<{ ctxId: string }>();
  const searchParams = useSearchParams();
  const ctxId = params.ctxId;
  const { data: ctx, error, reload } = useApiData<Ctx>(
    ctxId ? `/api/v1/contexts/${ctxId}` : null,
  );
  const { data: graph } = useApiData<GraphView>(
    ctxId ? `/api/v1/contexts/${ctxId}/graph` : null,
  );
  const [step, setStep] = useState<(typeof STEPS)[number]>(() =>
    initialStep(searchParams.get("step")),
  );
  useEffect(() => {
    setStep(initialStep(searchParams.get("step")));
  }, [searchParams]);
  const [validation, setValidation] = useState<Validation | null>(null);
  const [formulaExpr, setFormulaExpr] = useState(
    "limit_aed - (mtm_aed + pfe_aed - collateral_aed)",
  );
  const [formulaPreview, setFormulaPreview] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const kindCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const n of graph?.nodes ?? []) {
      counts[n.kind] = (counts[n.kind] ?? 0) + 1;
    }
    return counts;
  }, [graph]);

  async function runValidate() {
    setBusy(true);
    setMessage(null);
    const res = await apiPostJson<Validation>(`/api/v1/contexts/${ctxId}/validate`, {});
    setBusy(false);
    if (!res.ok) {
      setMessage(res.detail);
      return;
    }
    setValidation(res.data);
    setStep("VALIDATE");
  }

  async function runPublish() {
    setBusy(true);
    setMessage(null);
    const res = await apiPostJson<Ctx>(`/api/v1/contexts/${ctxId}/publish`, {});
    setBusy(false);
    if (!res.ok) {
      setMessage(res.detail);
      return;
    }
    setMessage(`Published ${res.data.id} v${res.data.version}`);
    setStep("PUBLISH");
    reload();
  }

  async function previewFormula() {
    const res = await apiPostJson<{
      ok: boolean;
      errors: string[];
      preview?: string;
    }>("/api/v1/contexts/formulas/validate", {
      expression: formulaExpr,
      result_type: "decimal",
      known_attributes: {
        limit_aed: "decimal",
        mtm_aed: "decimal",
        pfe_aed: "decimal",
        collateral_aed: "decimal",
      },
    });
    if (!res.ok) {
      setFormulaPreview(res.detail);
      return;
    }
    setFormulaPreview(
      res.data.ok
        ? res.data.preview ?? "Valid"
        : `Errors: ${res.data.errors.join("; ")}`,
    );
  }

  if (error) {
    return <p className="text-sm text-destructive">{error}</p>;
  }
  if (!ctx) {
    return <p className="text-sm text-muted-foreground">Loading context…</p>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title={ctx.name}
        description={`${ctx.id} · ${ctx.domain} · owner ${ctx.owner}`}
      >
        <div className="flex items-center gap-2">
          <Badge variant={ctx.status === "published" ? "default" : "outline"}>
            {ctx.status}
          </Badge>
          <span className="text-sm text-muted-foreground">v{ctx.version}</span>
        </div>
      </PageHeader>

      {ctx.impact_flag ? (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-950/40 dark:text-amber-100">
          {ctx.impact_flag}
        </div>
      ) : null}

      <div className="flex flex-wrap gap-1.5">
        {STEPS.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => setStep(s)}
            className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
              step === s
                ? "border-foreground bg-foreground text-background"
                : "border-border bg-card text-muted-foreground hover:text-foreground"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {message ? <p className="text-sm text-foreground">{message}</p> : null}

      {step === "DEFINE" ? (
        <Panel title="Define">
          <dl className="grid gap-2 text-sm sm:grid-cols-2">
            <Field label="Purpose" value={ctx.purpose || "—"} />
            <Field label="Description" value={ctx.description || "—"} />
            <Field label="Owner" value={ctx.owner} />
            <Field label="Steward" value={ctx.steward || "—"} />
          </dl>
        </Panel>
      ) : null}

      {step === "SELECT" ? (
        <Panel title="Select KPs and DPs">
          <div className="grid gap-4 md:grid-cols-2">
            <AssetList title="Knowledge Products" items={ctx.kp_refs.map((r) => `${r.id} @ ${r.version}`)} />
            <AssetList title="Data Products" items={ctx.dp_refs.map((r) => `${r.id} @ ${r.version}`)} />
          </div>
          <p className="mt-3 text-[12px] text-muted-foreground">
            Recommendations are available via{" "}
            <code className="rounded bg-muted px-1">GET /api/v1/contexts/{ctx.id}/recommendations</code>
            {" "}(keyword / synonym / attribute matching with binding confidence).
          </p>
        </Panel>
      ) : null}

      {step === "BIND" ? (
        <Panel title="Bindings">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-[11px] uppercase tracking-wide text-muted-foreground">
                <tr>
                  <th className="py-1 pr-3">Term</th>
                  <th className="py-1 pr-3">Type</th>
                  <th className="py-1 pr-3">KP</th>
                  <th className="py-1 pr-3">DP / attrs</th>
                  <th className="py-1">Confidence</th>
                </tr>
              </thead>
              <tbody>
                {ctx.bindings.map((b) => (
                  <tr key={b.id} className="border-t border-border/60">
                    <td className="py-2 pr-3 font-medium">{b.term}</td>
                    <td className="py-2 pr-3">{b.binding_type}</td>
                    <td className="py-2 pr-3 text-muted-foreground">{b.kp_id}</td>
                    <td className="py-2 pr-3 text-muted-foreground">
                      {b.binding_type === "knowledge_only"
                        ? "knowledge-only"
                        : `${b.dp_id ?? b.formula_id ?? "—"} ${b.attributes?.join(", ") ?? ""}`}
                    </td>
                    <td className="py-2">{b.confidence}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      ) : null}

      {step === "DERIVE" ? (
        <Panel title="Formula builder">
          <div className="space-y-3">
            <div className="space-y-1">
              <label className="text-[11px] text-muted-foreground">Expression</label>
              <Textarea
                value={formulaExpr}
                onChange={(e) => setFormulaExpr(e.target.value)}
                className="min-h-[72px] font-mono text-xs"
              />
            </div>
            <div className="flex gap-2">
              <Button type="button" variant="outline" onClick={() => void previewFormula()}>
                Validate & preview
              </Button>
            </div>
            {formulaPreview ? (
              <p className="text-sm text-muted-foreground">Business preview: {formulaPreview}</p>
            ) : null}
            <SectionTitle>Saved formulas</SectionTitle>
            <ul className="space-y-2 text-sm">
              {ctx.formulas.map((f) => (
                <li key={f.id} className="rounded-md border border-border px-3 py-2">
                  <div className="font-medium">{f.name}</div>
                  <div className="font-mono text-[11px] text-muted-foreground">{f.expression}</div>
                  <div className="text-[12px] text-muted-foreground">
                    {f.business_expression || f.preview}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </Panel>
      ) : null}

      {step === "VALIDATE" || step === "REVIEW" ? (
        <Panel title={step === "VALIDATE" ? "Validation" : "Review"}>
          <div className="mb-3 flex gap-2">
            <Button type="button" variant="outline" disabled={busy} onClick={() => void runValidate()}>
              Run validation
            </Button>
            <Button type="button" disabled={busy || ctx.status === "published"} onClick={() => void runPublish()}>
              Publish
            </Button>
          </div>
          {validation ? (
            <div className="space-y-2 text-sm">
              <p>
                Result:{" "}
                <span className={validation.ok ? "text-emerald-700" : "text-destructive"}>
                  {validation.ok ? "Ready to publish" : "Blocking errors"}
                </span>
              </p>
              {validation.errors.map((e) => (
                <p key={e} className="text-destructive">
                  • {e}
                </p>
              ))}
              {validation.warnings.map((w) => (
                <p key={w} className="text-amber-700 dark:text-amber-300">
                  • {w}
                </p>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              Intents {ctx.intents.length} · KPs {ctx.kp_refs.length} · DPs {ctx.dp_refs.length} ·
              Bindings {ctx.bindings.length} · Formulas {ctx.formulas.length}
            </p>
          )}
        </Panel>
      ) : null}

      {step === "PUBLISH" ? (
        <Panel title="Published subgraph">
          <p className="mb-3 text-sm text-muted-foreground">
            Published contexts are immutable with pinned KP/DP versions. Upstream KP/DP changes
            flag impacted contexts as REVIEW REQUIRED — never silent.
          </p>
          <Button type="button" disabled={busy || ctx.status === "published"} onClick={() => void runPublish()}>
            Publish new version
          </Button>
        </Panel>
      ) : null}

      <section className="grid gap-4 lg:grid-cols-[1.2fr_1fr]">
        <Panel title="Intents">
          <ul className="space-y-2 text-sm">
            {ctx.intents.map((intent) => (
              <li key={intent.id} className="rounded-md border border-border px-3 py-2">
                <div className="font-medium">{intent.name}</div>
                <div className="text-[12px] text-muted-foreground">{intent.description}</div>
              </li>
            ))}
          </ul>
        </Panel>
        <Panel title="Context subgraph">
          <div className="mb-2 flex flex-wrap gap-2 text-[11px] text-muted-foreground">
            {Object.entries(kindCounts).map(([kind, n]) => (
              <span key={kind} className="rounded border border-border px-1.5 py-0.5">
                {kind}: {n}
              </span>
            ))}
          </div>
          <GraphCanvas graph={graph} />
        </Panel>
      </section>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg border border-border bg-card p-4">
      <SectionTitle>{title}</SectionTitle>
      {children}
    </section>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[11px] text-muted-foreground">{label}</dt>
      <dd className="mt-0.5">{value}</dd>
    </div>
  );
}

function AssetList({ title, items }: { title: string; items: string[] }) {
  return (
    <div>
      <h3 className="mb-2 text-[12px] font-medium">{title}</h3>
      <ul className="space-y-1 text-sm text-muted-foreground">
        {items.map((item) => (
          <li key={item} className="rounded border border-border/70 px-2 py-1">
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}

function GraphCanvas({ graph }: { graph: GraphView | null }) {
  if (!graph?.nodes?.length) {
    return <p className="text-sm text-muted-foreground">No graph nodes yet.</p>;
  }
  const width = 420;
  const height = 280;
  const cx = width / 2;
  const cy = height / 2;
  const radius = 110;
  const positions = new Map<string, { x: number; y: number }>();
  graph.nodes.forEach((node, i) => {
    const angle = (2 * Math.PI * i) / graph.nodes.length - Math.PI / 2;
    positions.set(node.id, {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    });
  });
  const color: Record<string, string> = {
    context: "#1e293b",
    intent: "#2563eb",
    kp: "#0f766e",
    dp: "#a16207",
    binding: "#7c3aed",
    formula: "#be123c",
    term: "#475569",
    attribute: "#64748b",
  };

  return (
    <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full rounded-md border border-border bg-muted/20">
      {graph.edges.map((e, idx) => {
        const a = positions.get(e.source);
        const b = positions.get(e.target);
        if (!a || !b) return null;
        return (
          <line
            key={`${e.source}-${e.target}-${idx}`}
            x1={a.x}
            y1={a.y}
            x2={b.x}
            y2={b.y}
            stroke="currentColor"
            className="text-border"
            strokeWidth={1}
          />
        );
      })}
      {graph.nodes.map((n) => {
        const p = positions.get(n.id)!;
        return (
          <g key={n.id}>
            <circle cx={p.x} cy={p.y} r={n.kind === "context" ? 10 : 7} fill={color[n.kind] ?? "#64748b"} />
            <text x={p.x} y={p.y + 18} textAnchor="middle" className="fill-foreground" fontSize={8}>
              {n.label.length > 18 ? `${n.label.slice(0, 16)}…` : n.label}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
