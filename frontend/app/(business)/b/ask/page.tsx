"use client";

import { useMemo, useState } from "react";
import { PageHeader } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { apiPostJson } from "@/lib/api";

type Metric = {
  id: string;
  label: string;
  value: string;
  unit: string;
  currency?: string | null;
};

type Evidence = { kind: string; ref: string; snippet: string };

type BiPayload = {
  kind: "table" | "chart";
  title: string;
  columns: string[];
  rows: string[][];
  series?: { name: string; value: number }[];
};

type ShowYourWork = {
  context_id?: string | null;
  intent_id?: string | null;
  kp_ids: string[];
  dp_ids: string[];
  bindings: string[];
  query_description: string;
  lineage: string[];
  audit_id?: string | null;
  as_of?: string | null;
  approval_required?: boolean;
  approval_reason?: string | null;
};

type ChatAnswer = {
  decision?: string | null;
  summary: string;
  context_id?: string | null;
  intent_id?: string | null;
  kp_ids: string[];
  dp_ids: string[];
  metrics: Metric[];
  evidence: Evidence[];
  bi: BiPayload[];
  show_your_work?: ShowYourWork | null;
  audit_id?: string | null;
  status: string;
};

type Turn = {
  question: string;
  answer: ChatAnswer;
};

const HEROES = [
  {
    label: "Bank X limit headroom",
    question: "New USD 10M FX swap with Bank X: is there limit headroom?",
    use_case_id: "UC-CPTY-LIMIT",
  },
  {
    label: "Credit decision",
    question: "Is CUST-RET-5501 eligible for an AED 250k personal loan?",
    use_case_id: "UC-CREDIT-DECISION",
  },
  {
    label: "AED surplus placement",
    question: "AED surplus at maturity — place it, hold it, or fund a gap?",
    use_case_id: "UC-FUNDING-LIQUIDITY",
  },
  {
    label: "FX desk PnL",
    question: "Why did USD/AED desk PnL move -1.2M AED today?",
    use_case_id: "UC-FX-DAILY-PNL",
  },
];

export default function AskPage() {
  const [question, setQuestion] = useState(HEROES[0].question);
  const [useCaseId, setUseCaseId] = useState<string | undefined>(HEROES[0].use_case_id);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [approvalNote, setApprovalNote] = useState<string | null>(null);

  const persona = useMemo(() => {
    if (typeof document === "undefined") return "treasury_manager";
    // Demo cookie is an opaque token; default business persona for chat authz demos.
    return "treasury_manager";
  }, []);

  async function submit(nextQuestion?: string, nextUseCase?: string) {
    const q = (nextQuestion ?? question).trim();
    if (!q) return;
    setBusy(true);
    setError(null);
    setApprovalNote(null);
    const res = await apiPostJson<ChatAnswer>("/api/v1/chat/ask", {
      question: q,
      use_case_id: nextUseCase ?? useCaseId ?? null,
      persona,
    });
    setBusy(false);
    if (!res.ok) {
      setError(res.detail);
      return;
    }
    setTurns((prev) => [{ question: q, answer: res.data }, ...prev]);
    if (res.data.show_your_work?.approval_required) {
      setApprovalNote(
        res.data.show_your_work.approval_reason ??
          "High-impact action — human approval required before execution.",
      );
    }
  }

  const latest = turns[0]?.answer;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Ask in context"
        description="Business questions answered from published contexts with KP rules, gold data, evidence and audit — not a free-form chatbot."
      />

      <div className="flex flex-wrap gap-2">
        {HEROES.map((h) => (
          <Button
            key={h.use_case_id}
            type="button"
            size="sm"
            variant="outline"
            onClick={() => {
              setQuestion(h.question);
              setUseCaseId(h.use_case_id);
              void submit(h.question, h.use_case_id);
            }}
          >
            {h.label}
          </Button>
        ))}
      </div>

      <div className="rounded-lg border border-border bg-card p-4">
        <Textarea
          value={question}
          onChange={(e) => {
            setQuestion(e.target.value);
            setUseCaseId(undefined);
          }}
          className="min-h-[88px]"
          placeholder="Ask a treasury or credit question…"
        />
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <Button type="button" disabled={busy} onClick={() => void submit()}>
            {busy ? "Working…" : "Ask"}
          </Button>
          <span className="text-[12px] text-muted-foreground">Persona: {persona}</span>
        </div>
        {error ? <p className="mt-2 text-sm text-destructive">{error}</p> : null}
        {approvalNote ? (
          <div className="mt-3 rounded-md border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-950 dark:border-amber-700 dark:bg-amber-950/30 dark:text-amber-100">
            <div className="font-medium">Human approval handoff</div>
            <p className="mt-1">{approvalNote}</p>
            <div className="mt-2 flex gap-2">
              <Button
                type="button"
                size="sm"
                onClick={() => setApprovalNote("Approval recorded (simulated) — proceed with booking.")}
              >
                Approve
              </Button>
              <Button type="button" size="sm" variant="outline" onClick={() => setApprovalNote(null)}>
                Dismiss
              </Button>
            </div>
          </div>
        ) : null}
      </div>

      {latest ? <AnswerCard answer={latest} /> : null}

      {turns.length > 1 ? (
        <section className="space-y-3">
          <h2 className="text-[11px] font-medium tracking-wide text-muted-foreground">Earlier</h2>
          {turns.slice(1).map((t) => (
            <div key={t.answer.audit_id ?? t.question} className="rounded-lg border border-border/70 px-3 py-2 text-sm">
              <div className="text-muted-foreground">{t.question}</div>
              <div className="mt-1">{t.answer.summary}</div>
            </div>
          ))}
        </section>
      ) : null}
    </div>
  );
}

function AnswerCard({ answer }: { answer: ChatAnswer }) {
  const work = answer.show_your_work;
  return (
    <div className="grid gap-4 lg:grid-cols-[1.35fr_1fr]">
      <section className="space-y-4 rounded-lg border border-border bg-card p-4">
        <div className="flex flex-wrap items-center gap-2">
          {answer.decision ? (
            <Badge variant={decisionVariant(answer.decision)}>{answer.decision}</Badge>
          ) : null}
          <span className="text-[12px] text-muted-foreground">
            {answer.context_id} · {answer.intent_id}
          </span>
        </div>
        <p className="text-[15px] leading-relaxed text-foreground">{answer.summary}</p>

        {answer.metrics?.length ? (
          <div className="grid gap-2 sm:grid-cols-3">
            {answer.metrics.map((m) => (
              <div key={m.id} className="rounded-md border border-border/80 px-3 py-2">
                <div className="text-[11px] text-muted-foreground">{m.label}</div>
                <div className="mt-1 text-lg font-semibold tracking-tight">
                  {formatMetric(m)}
                </div>
              </div>
            ))}
          </div>
        ) : null}

        {answer.bi?.map((block) => (
          <div key={block.title} className="overflow-x-auto rounded-md border border-border/80">
            <div className="border-b border-border px-3 py-2 text-[12px] font-medium">
              {block.title}
            </div>
            {block.kind === "table" ? (
              <table className="w-full text-left text-sm">
                <thead className="text-[11px] text-muted-foreground">
                  <tr>
                    {block.columns.map((c) => (
                      <th key={c} className="px-3 py-1.5 font-medium">
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {block.rows.map((row, idx) => (
                    <tr key={idx} className="border-t border-border/60">
                      {row.map((cell, cidx) => (
                        <td key={cidx} className="px-3 py-1.5">
                          {cell}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <div className="space-y-1.5 p-3">
                {(block.series ?? []).map((s) => (
                  <div key={s.name} className="flex items-center gap-2 text-sm">
                    <div className="w-40 shrink-0 text-muted-foreground">{s.name}</div>
                    <div
                      className="h-2 rounded bg-foreground/80"
                      style={{
                        width: `${Math.min(100, Math.abs(s.value) / 12000)}%`,
                        minWidth: 4,
                      }}
                    />
                    <div className="tabular-nums">{s.value.toLocaleString()}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}

        {answer.evidence?.length ? (
          <div>
            <h3 className="mb-2 text-[11px] font-medium tracking-wide text-muted-foreground">
              Evidence
            </h3>
            <ul className="space-y-2 text-sm">
              {answer.evidence.map((e) => (
                <li key={`${e.kind}-${e.ref}-${e.snippet.slice(0, 24)}`} className="rounded-md border border-border/70 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
                    {e.kind} · {e.ref}
                  </div>
                  <p className="mt-1">{e.snippet}</p>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>

      <aside className="rounded-lg border border-border bg-card p-4">
        <h3 className="text-[13px] font-semibold tracking-tight">Show your work</h3>
        <p className="mt-1 text-[12px] text-muted-foreground">
          Runtime path: classify intent → select published context → retrieve KP rules & DP
          bindings → bounded gold query → evaluate → audit.
        </p>
        {work ? (
          <dl className="mt-4 space-y-3 text-sm">
            <WorkItem label="Context" value={work.context_id ?? "—"} />
            <WorkItem label="Intent" value={work.intent_id ?? "—"} />
            <WorkItem label="KPs" value={work.kp_ids.join(", ") || "—"} />
            <WorkItem label="DPs" value={work.dp_ids.join(", ") || "—"} />
            <WorkItem label="Bindings" value={work.bindings.join(", ") || "—"} />
            <WorkItem label="Query" value={work.query_description || "—"} />
            <WorkItem label="Lineage" value={work.lineage.join(" → ") || "—"} />
            <WorkItem label="As-of" value={work.as_of ?? "—"} />
            <WorkItem label="Audit id" value={work.audit_id ?? answer.audit_id ?? "—"} />
          </dl>
        ) : (
          <p className="mt-3 text-sm text-muted-foreground">No runtime trace on this answer.</p>
        )}
      </aside>
    </div>
  );
}

function WorkItem({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-[11px] text-muted-foreground">{label}</dt>
      <dd className="mt-0.5 break-words font-mono text-[12px] leading-relaxed">{value}</dd>
    </div>
  );
}

function formatMetric(m: Metric): string {
  if (m.unit === "ratio") {
    const n = Number(m.value);
    if (!Number.isNaN(n) && n <= 2) return `${(n * 100).toFixed(1)}%`;
  }
  if (m.currency) return `${m.currency} ${Number(m.value).toLocaleString()}`;
  return m.value;
}

function decisionVariant(
  decision: string,
): "default" | "secondary" | "destructive" | "outline" {
  const d = decision.toLowerCase();
  if (d.includes("approve") || d.includes("place")) return "default";
  if (d.includes("block") || d.includes("decline") || d.includes("escalate")) return "destructive";
  if (d.includes("refer") || d.includes("hold")) return "secondary";
  return "outline";
}
