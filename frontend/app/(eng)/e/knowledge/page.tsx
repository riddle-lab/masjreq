"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { ConnectorBadges } from "@/components/eng/connector-badges";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { apiGetJson, apiPostJson, API_BASE, toClientApiUrl } from "@/lib/api";
import { cn } from "@/lib/utils";

type TabId = "create" | "review" | "catalog" | "conflicts" | "config";

type KpSummary = {
  id: string;
  name: string;
  domain: string;
  status: string;
  version: string;
  owner: string;
  business_summary: string;
  business_unit?: string;
  confidence_overall?: string;
};

type KnowledgeRule = {
  id: string;
  name: string;
  business_rule: string;
  confidence?: { level?: string; rationale?: string };
  source?: { page?: number; section?: string; snippet?: string };
  dependencies?: string[];
  if_rule_fails?: { decision?: string; reason?: string };
};

type KnowledgeProduct = KpSummary & {
  keywords?: string[];
  synonyms?: string[];
  decisions_supported?: string[];
  rules?: KnowledgeRule[];
  thresholds_and_limits?: { name: string; value: string; unit?: string; description?: string }[];
  exceptions?: { name: string; if_exception_applies: string; decision?: string }[];
  derived_terms?: { term: string; business_formula?: string; definition?: string }[];
  decision_flow?: { steps?: string[]; nodes?: { id: string; label: string; next_steps?: string[] }[] };
  entities?: { entity: string; attributes: string[] }[];
  governance?: {
    owner?: string;
    steward?: string;
    expiry_date?: string;
    review_cadence?: string;
    approved_by?: string;
    requires_supervisor?: boolean;
    authoritative?: boolean;
  };
  confidence?: { level?: string; rationale?: string };
  source?: { document_id?: string; document_name?: string; page?: number; snippet?: string };
  audit_trail?: { ts: string; actor: string; action: string; detail?: string; comment?: string }[];
};

type DocItem = {
  id: string;
  name: string;
  filename: string;
  page_count: number;
  domain_hint?: string;
};

type ConflictItem = {
  id: string;
  kind: string;
  severity: string;
  title: string;
  summary: string;
  overlap_score: number;
  left: { kp_id: string; name: string; highlight: string; owner: string };
  right: { kp_id: string; name: string; highlight: string; owner: string };
  suggested_authoritative?: string;
  owner_decision_options: string[];
};

type DomainConfig = {
  domain: string;
  version: string;
  owner: string;
  boundary_guidance: string;
  prompt_template: string;
  components_to_extract: string[];
  taxonomy: string[];
};

const TABS: { id: TabId; label: string; hint: string }[] = [
  { id: "create", label: "Create", hint: "Upload & extract" },
  { id: "review", label: "Review", hint: "30–45s policy card" },
  { id: "catalog", label: "Catalog", hint: "Search & retrieve" },
  { id: "conflicts", label: "Conflicts", hint: "Side-by-side" },
  { id: "config", label: "Configuration", hint: "Domain prompts" },
];

function statusVariant(status: string): "default" | "secondary" | "outline" | "destructive" {
  if (status === "approved" || status === "published") return "default";
  if (status === "ready_for_review" || status === "in_review") return "secondary";
  if (status === "retired" || status === "superseded" || status === "expired") return "destructive";
  return "outline";
}

function confidenceClass(level?: string): string {
  if (level === "high") return "text-emerald-700 bg-emerald-50 border-emerald-200";
  if (level === "low") return "text-amber-800 bg-amber-50 border-amber-200";
  return "text-slate-700 bg-slate-50 border-slate-200";
}

export default function KnowledgePage() {
  const [tab, setTab] = useState<TabId>("review");
  const [kps, setKps] = useState<KpSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<KnowledgeProduct | null>(null);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<string>("");
  const [manifest, setManifest] = useState<Record<string, unknown> | null>(null);
  const [sideView, setSideView] = useState<{ pages?: { page: number; text: string; section?: string }[] } | null>(null);
  const [conflicts, setConflicts] = useState<ConflictItem[]>([]);
  const [configs, setConfigs] = useState<DomainConfig[]>([]);
  const [catalogQ, setCatalogQ] = useState("headroom");
  const [catalogItems, setCatalogItems] = useState<Record<string, unknown>[]>([]);
  const [editMode, setEditMode] = useState(false);
  const [editSummary, setEditSummary] = useState("");
  const [changeReason, setChangeReason] = useState("");
  const [comment, setComment] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [delta, setDelta] = useState<Record<string, unknown> | null>(null);

  const reloadKps = useCallback(async () => {
    const data = await apiGetJson<{ items: KpSummary[] }>("/api/v1/knowledge/kps");
    setKps(data.items);
    if (!selectedId && data.items.length) {
      // Demo path: open the unapproved desk-limit note so Approve vs enterprise band is visible.
      const deskNote = data.items.find((k) => k.id === "KP-CPTY-DESK-LIMIT-NOTE");
      const pending = data.items.find((k) =>
        ["ready_for_review", "in_review", "extracted", "draft"].includes(k.status),
      );
      setSelectedId(deskNote?.id ?? pending?.id ?? data.items[0].id);
    }
  }, [selectedId]);

  const reloadDetail = useCallback(async (id: string) => {
    const kp = await apiGetJson<KnowledgeProduct>(`/api/v1/knowledge/kps/${id}`);
    setDetail(kp);
    setEditSummary(kp.business_summary);
    setEditMode(false);
    if (kp.source?.document_id) {
      try {
        const side = await apiGetJson<{ pages?: { page: number; text: string; section?: string }[] }>(
          `/api/v1/knowledge/documents/${kp.source.document_id}/side-view`,
        );
        setSideView(side);
      } catch {
        setSideView(null);
      }
    } else {
      setSideView(null);
    }
  }, []);

  useEffect(() => {
    void (async () => {
      await apiPostJson("/api/v1/knowledge/bootstrap", {});
      await reloadKps();
      const d = await apiGetJson<{ items: DocItem[] }>("/api/v1/knowledge/documents");
      setDocs(d.items);
      if (d.items.length) setSelectedDoc(d.items[0].id);
      const cfg = await apiGetJson<{ domains: DomainConfig[] }>("/api/v1/knowledge/config");
      setConfigs(cfg.domains);
      const cf = await apiGetJson<{ items: ConflictItem[] }>("/api/v1/knowledge/conflicts");
      setConflicts(cf.items);
    })().catch((err) => setMessage(err instanceof Error ? err.message : "load failed"));
  }, [reloadKps]);

  useEffect(() => {
    if (selectedId) void reloadDetail(selectedId).catch(() => setDetail(null));
  }, [selectedId, reloadDetail]);

  const reviewList = useMemo(
    () =>
      kps.filter((k) =>
        ["ready_for_review", "in_review", "extracted", "draft"].includes(k.status),
      ),
    [kps],
  );

  const flowMermaid = useMemo(() => {
    if (!detail?.decision_flow?.steps?.length) return "";
    const steps = detail.decision_flow.steps;
    const lines = ["flowchart LR", "  Start([Start]) --> S1"];
    steps.forEach((step, i) => {
      const id = `S${i + 1}`;
      const next = i + 1 < steps.length ? `S${i + 2}` : "End";
      lines.push(`  ${id}["${step.replace(/_/g, " ")}"] --> ${next}`);
    });
    lines.push("  End([End])");
    return lines.join("\n");
  }, [detail]);

  async function runDiscover() {
    if (!selectedDoc) return;
    setBusy(true);
    setMessage(null);
    const res = await apiPostJson<Record<string, unknown>>("/api/v1/knowledge/discover", {
      document_id: selectedDoc,
    });
    setBusy(false);
    if (!res.ok) {
      setMessage(res.detail);
      return;
    }
    setManifest(res.data);
    setMessage("Proposed KP boundaries ready — review before extraction.");
  }

  async function runExtract() {
    if (!selectedDoc) return;
    setBusy(true);
    setMessage(null);
    const boundaries = (manifest?.proposed_kps as Record<string, unknown>[] | undefined) ?? undefined;
    const res = await apiPostJson<{ saved: string[] }>("/api/v1/knowledge/extract", {
      document_id: selectedDoc,
      approved_boundaries: boundaries,
      persist: true,
    });
    setBusy(false);
    if (!res.ok) {
      setMessage(res.detail);
      return;
    }
    setMessage(`Extracted and saved: ${(res.data.saved ?? []).join(", ")}`);
    await reloadKps();
    setTab("review");
  }

  async function uploadFile(file: File) {
    setBusy(true);
    setMessage(null);
    const form = new FormData();
    form.append("file", file);
    form.append("uploaded_by", "governance_lead");
    try {
      const res = await fetch(toClientApiUrl("/api/v1/knowledge/documents"), {
        method: "POST",
        body: form,
      });
      if (!res.ok) throw new Error(`Upload failed: HTTP ${res.status}`);
      const doc = (await res.json()) as DocItem;
      setMessage(`Uploaded ${doc.name}`);
      const d = await apiGetJson<{ items: DocItem[] }>("/api/v1/knowledge/documents");
      setDocs(d.items);
      setSelectedDoc(doc.id);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function reviewAction(action: "approve" | "reject" | "return" | "edit") {
    if (!selectedId) return;
    setBusy(true);
    setMessage(null);
    const body: Record<string, unknown> = {
      action,
      actor: "governance_lead",
      comment,
      change_reason: changeReason,
    };
    if (action === "edit") {
      body.edits = { business_summary: editSummary };
    }
    const res = await apiPostJson<{ message: string; routed_to_supervisor?: boolean }>(
      `/api/v1/knowledge/kps/${selectedId}/review`,
      body,
    );
    setBusy(false);
    if (!res.ok) {
      setMessage(res.detail);
      return;
    }
    setMessage(
      res.data.message + (res.data.routed_to_supervisor ? " (routed to supervisor)" : ""),
    );
    setComment("");
    setChangeReason("");
    await reloadKps();
    await reloadDetail(selectedId);
    const cf = await apiGetJson<{ items: ConflictItem[] }>("/api/v1/knowledge/conflicts");
    setConflicts(cf.items);
  }

  async function runCatalogSearch() {
    const data = await apiGetJson<{ items: Record<string, unknown>[] }>(
      `/api/v1/knowledge/catalog/search?q=${encodeURIComponent(catalogQ)}&approved_effective_only=true`,
    );
    setCatalogItems(data.items);
  }

  async function loadDelta() {
    if (!selectedId) return;
    try {
      const data = await apiGetJson<Record<string, unknown>>(
        `/api/v1/knowledge/kps/${selectedId}/delta?from_version=0.9.0`,
      );
      setDelta(data);
      setMessage("Loaded v0.9.0 → current delta");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "delta unavailable");
      setDelta(null);
    }
  }

  async function decideConflict(c: ConflictItem, decision: string) {
    setBusy(true);
    const res = await apiPostJson<{ message: string }>("/api/v1/knowledge/conflicts/decide", {
      conflict_id: c.id,
      decision,
      authoritative_kp_id: c.suggested_authoritative,
      actor: "governance_lead",
      comment: "Owner decision from conflict UI — no auto-merge",
    });
    setBusy(false);
    setMessage(res.ok ? res.data.message : res.detail);
    const cf = await apiGetJson<{ items: ConflictItem[] }>("/api/v1/knowledge/conflicts");
    setConflicts(cf.items);
    await reloadKps();
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Knowledge products"
        description="Extract, review and govern policy knowledge in plain English — reviewable in about 40 seconds."
      >
        <div className="flex flex-wrap gap-2">
          {TABS.map((t) => (
            <Button
              key={t.id}
              size="sm"
              variant={tab === t.id ? "default" : "outline"}
              onClick={() => setTab(t.id)}
            >
              {t.label}
            </Button>
          ))}
        </div>
      </PageHeader>

      <div className="rounded-lg border border-dashed border-border bg-card/60 px-3 py-2">
        <p className="mb-1.5 text-[11px] text-muted-foreground">
          Enterprise connector health (simulated) · private LLM via{" "}
          <code className="rounded bg-muted px-1">data360.ai.ask_private_llm</code>
        </p>
        <ConnectorBadges compact />
      </div>

      {message ? (
        <p className="rounded-md border border-sky-200 bg-sky-50 px-3 py-2 text-sm text-sky-900">
          {message}
        </p>
      ) : null}

      {tab === "create" ? (
        <section className="grid gap-4 lg:grid-cols-[280px_1fr]">
          <div className="space-y-3 rounded-lg border border-border bg-card p-4">
            <SectionTitle>Documents</SectionTitle>
            <label className="block text-xs text-muted-foreground">
              Upload PDF / DOCX / TXT
              <input
                type="file"
                accept=".pdf,.docx,.txt,.md"
                className="mt-1 block w-full text-xs"
                onChange={(e) => {
                  const f = e.target.files?.[0];
                  if (f) void uploadFile(f);
                }}
              />
            </label>
            <ul className="max-h-[420px] space-y-1 overflow-auto text-sm">
              {docs.map((d) => (
                <li key={d.id}>
                  <button
                    type="button"
                    className={cn(
                      "w-full rounded-md px-2 py-1.5 text-left hover:bg-muted",
                      selectedDoc === d.id && "bg-muted font-medium",
                    )}
                    onClick={() => setSelectedDoc(d.id)}
                  >
                    <div>{d.name}</div>
                    <div className="text-[11px] text-muted-foreground">
                      {d.filename} · {d.page_count} page(s)
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          </div>
          <div className="space-y-3 rounded-lg border border-border bg-card p-4">
            <SectionTitle>Guided creation</SectionTitle>
            <p className="text-sm text-muted-foreground">
              1) Discover proposed KP boundaries · 2) Confirm · 3) Extract cohesive multi-rule KPs
              with evidence. Deterministic heuristic extractor — no external API.
            </p>
            <div className="flex flex-wrap gap-2">
              <Button size="sm" disabled={busy || !selectedDoc} onClick={() => void runDiscover()}>
                Discover boundaries
              </Button>
              <Button
                size="sm"
                variant="secondary"
                disabled={busy || !selectedDoc || !manifest}
                onClick={() => void runExtract()}
              >
                Extract approved boundaries
              </Button>
            </div>
            {manifest ? (
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground">
                  Repeatability key: {String(manifest.repeatable_key ?? "")}
                </p>
                <ul className="space-y-2">
                  {((manifest.proposed_kps as Record<string, unknown>[]) ?? []).map((p) => (
                    <li key={String(p.proposed_id)} className="rounded-md border border-border p-3">
                      <div className="flex items-center justify-between gap-2">
                        <div className="font-medium">{String(p.name)}</div>
                        <Badge variant="outline">{String(p.confidence)}</Badge>
                      </div>
                      <p className="mt-1 text-sm text-muted-foreground">{String(p.description)}</p>
                      <p className="mt-1 text-[11px] text-muted-foreground">
                        Coverage: {((p.source_coverage as string[]) ?? []).join(" · ") || "—"}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">
                Select a WS-A policy document (try counterparty limit v2 or desk note) and discover
                boundaries.
              </p>
            )}
          </div>
        </section>
      ) : null}

      {tab === "review" ? (
        <section className="grid min-h-[70vh] gap-3 lg:grid-cols-[240px_minmax(0,1fr)_280px]">
          <aside className="rounded-lg border border-border bg-card p-3">
            <SectionTitle>From document / queue</SectionTitle>
            <ul className="max-h-[68vh] space-y-1 overflow-auto text-sm">
              {(reviewList.length ? reviewList : kps).map((k) => (
                <li key={k.id}>
                  <button
                    type="button"
                    className={cn(
                      "w-full rounded-md px-2 py-2 text-left hover:bg-muted",
                      selectedId === k.id && "bg-muted",
                    )}
                    onClick={() => setSelectedId(k.id)}
                  >
                    <div className="font-medium leading-snug">{k.name}</div>
                    <div className="mt-1 flex flex-wrap gap-1">
                      <Badge variant={statusVariant(k.status)}>{k.status}</Badge>
                      <Badge variant="outline" className={confidenceClass(k.confidence_overall)}>
                        {k.confidence_overall ?? "—"}
                      </Badge>
                    </div>
                  </button>
                </li>
              ))}
            </ul>
          </aside>

          <div className="rounded-lg border border-border bg-card p-4">
            {detail ? (
              <div className="space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h2 className="text-xl font-semibold tracking-tight">{detail.name}</h2>
                    <p className="mt-1 text-xs text-muted-foreground">
                      {detail.id} · v{detail.version} · {detail.owner} · {detail.domain}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" disabled={busy} onClick={() => void reviewAction("approve")}>
                      Approve
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={busy}
                      onClick={() => setEditMode((v) => !v)}
                    >
                      Edit
                    </Button>
                    <Button
                      size="sm"
                      variant="destructive"
                      disabled={busy}
                      onClick={() => void reviewAction("reject")}
                    >
                      Reject
                    </Button>
                  </div>
                </div>

                <p className="text-[11px] text-muted-foreground">
                  Target review SLA: 30–45 seconds — summary, decisions, rules, thresholds,
                  exceptions, owner, status.
                </p>

                {editMode ? (
                  <div className="space-y-2 rounded-md border border-dashed border-border p-3">
                    <label className="block text-xs font-medium">
                      Business summary (before → after)
                      <textarea
                        className="mt-1 min-h-24 w-full rounded-md border border-input bg-background px-2 py-1.5 text-sm"
                        value={editSummary}
                        onChange={(e) => setEditSummary(e.target.value)}
                      />
                    </label>
                    <p className="text-xs text-muted-foreground">
                      Before: {detail.business_summary}
                    </p>
                    <input
                      className="w-full rounded-md border border-input bg-background px-2 py-1.5 text-sm"
                      placeholder="Change reason"
                      value={changeReason}
                      onChange={(e) => setChangeReason(e.target.value)}
                    />
                    <textarea
                      className="min-h-16 w-full rounded-md border border-input bg-background px-2 py-1.5 text-sm"
                      placeholder="Reviewer comments"
                      value={comment}
                      onChange={(e) => setComment(e.target.value)}
                    />
                    <Button size="sm" disabled={busy} onClick={() => void reviewAction("edit")}>
                      Save edit
                    </Button>
                  </div>
                ) : (
                  <p className="text-sm leading-relaxed">{detail.business_summary}</p>
                )}

                <div className="flex flex-wrap gap-2">
                  {(detail.decisions_supported ?? []).map((d) => (
                    <Badge key={d} variant="secondary">
                      {d}
                    </Badge>
                  ))}
                </div>

                <div>
                  <SectionTitle>Plain-English rules</SectionTitle>
                  <ul className="space-y-2">
                    {(detail.rules ?? []).map((r) => (
                      <li key={r.id} className="rounded-md border border-border/80 p-3">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-sm font-medium">
                            {r.id}: {r.name || "Rule"}
                          </span>
                          <Badge
                            variant="outline"
                            className={confidenceClass(r.confidence?.level)}
                          >
                            {r.confidence?.level ?? "—"}
                          </Badge>
                        </div>
                        <p className="mt-1 text-sm">{r.business_rule}</p>
                        {r.confidence?.rationale ? (
                          <p className="mt-1 text-[11px] text-muted-foreground">
                            Why: {r.confidence.rationale}
                          </p>
                        ) : null}
                        {r.source?.snippet ? (
                          <p className="mt-1 text-[11px] text-muted-foreground">
                            Evidence p.{r.source.page ?? "?"} — “{r.source.snippet}”
                          </p>
                        ) : null}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="grid gap-3 md:grid-cols-2">
                  <div>
                    <SectionTitle>Thresholds & limits</SectionTitle>
                    <ul className="space-y-1 text-sm">
                      {(detail.thresholds_and_limits ?? []).map((t) => (
                        <li key={t.name}>
                          <span className="font-medium">{t.name}</span>: {t.value} {t.unit}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <SectionTitle>Exceptions</SectionTitle>
                    <ul className="space-y-1 text-sm">
                      {(detail.exceptions ?? []).map((e) => (
                        <li key={e.name}>
                          <span className="font-medium">{e.name}</span> — {e.if_exception_applies}
                        </li>
                      ))}
                      {!detail.exceptions?.length ? (
                        <li className="text-muted-foreground">None highlighted</li>
                      ) : null}
                    </ul>
                  </div>
                </div>

                <div>
                  <SectionTitle>Decision flow</SectionTitle>
                  <div className="overflow-x-auto rounded-md bg-muted/40 p-3 font-mono text-[11px] leading-relaxed">
                    {flowMermaid || "No flow"}
                  </div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {(detail.decision_flow?.steps ?? []).map((s, i) => (
                      <span
                        key={s}
                        className="inline-flex items-center gap-1 rounded-md border border-border bg-background px-2 py-1 text-xs"
                      >
                        <span className="text-muted-foreground">{i + 1}.</span>
                        {s.replace(/_/g, " ")}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="grid gap-3 md:grid-cols-2">
                  <div>
                    <SectionTitle>Keywords & terms</SectionTitle>
                    <p className="text-sm">{(detail.keywords ?? []).join(", ")}</p>
                    <p className="mt-1 text-xs text-muted-foreground">
                      Synonyms: {(detail.synonyms ?? []).join(", ") || "—"}
                    </p>
                  </div>
                  <div>
                    <SectionTitle>Governance</SectionTitle>
                    <ul className="text-xs text-muted-foreground">
                      <li>Owner: {detail.governance?.owner ?? detail.owner}</li>
                      <li>Steward: {detail.governance?.steward ?? "—"}</li>
                      <li>Expiry: {detail.governance?.expiry_date ?? "—"}</li>
                      <li>Cadence: {detail.governance?.review_cadence ?? "—"}</li>
                      <li>
                        Supervisor route:{" "}
                        {detail.governance?.requires_supervisor ? "yes" : "no"}
                      </li>
                    </ul>
                  </div>
                </div>

                {selectedId === "KP-CPTY-LIMIT-HEADROOM" ? (
                  <div>
                    <Button size="sm" variant="outline" onClick={() => void loadDelta()}>
                      Compare v0.9.0 (75%) → current (80%)
                    </Button>
                    {delta ? (
                      <pre className="mt-2 max-h-48 overflow-auto rounded-md bg-muted/50 p-2 text-[11px]">
                        {JSON.stringify(delta, null, 2)}
                      </pre>
                    ) : null}
                  </div>
                ) : null}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">Select a knowledge product.</p>
            )}
          </div>

          <aside className="rounded-lg border border-border bg-card p-3">
            <SectionTitle>Source pages</SectionTitle>
            <div className="max-h-[68vh] space-y-3 overflow-auto text-xs">
              {(sideView?.pages ?? []).length ? (
                sideView?.pages?.map((p) => (
                  <article key={p.page} className="rounded-md border border-border/70 p-2">
                    <div className="mb-1 font-medium">
                      Page {p.page}
                      {p.section ? ` · ${p.section}` : ""}
                    </div>
                    <p className="whitespace-pre-wrap text-muted-foreground">{p.text}</p>
                  </article>
                ))
              ) : (
                <p className="text-muted-foreground">
                  Source side-view appears after documents are imported (WS-A `data/docs`).
                  {detail?.source?.snippet ? (
                    <>
                      {" "}
                      Snippet: “{detail.source.snippet}”
                    </>
                  ) : null}
                </p>
              )}
            </div>
          </aside>
        </section>
      ) : null}

      {tab === "catalog" ? (
        <section className="space-y-3 rounded-lg border border-border bg-card p-4">
          <SectionTitle>Catalog & search</SectionTitle>
          <div className="flex flex-wrap gap-2">
            <input
              className="min-w-[240px] flex-1 rounded-md border border-input bg-background px-2 py-1.5 text-sm"
              value={catalogQ}
              onChange={(e) => setCatalogQ(e.target.value)}
              placeholder="Search keywords, entities, decisions…"
            />
            <Button size="sm" onClick={() => void runCatalogSearch()}>
              Search approved
            </Button>
            <Link
              href={`${API_BASE}/api/v1/knowledge/mcp`}
              className="inline-flex h-8 items-center rounded-lg border border-border px-2.5 text-sm"
              target="_blank"
            >
              MCP descriptor
            </Link>
          </div>
          <ul className="space-y-2">
            {catalogItems.map((item) => (
              <li key={String(item.id)} className="rounded-md border border-border p-3 text-sm">
                <div className="font-medium">
                  {String(item.name)}{" "}
                  <span className="text-xs text-muted-foreground">{String(item.id)}</span>
                </div>
                <p className="mt-1 text-muted-foreground">{String(item.business_summary ?? "")}</p>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {tab === "conflicts" ? (
        <section className="space-y-3">
          <p className="text-sm text-muted-foreground">
            Overlap and threshold conflicts (e.g. enterprise 80% vs desk 85%). Owner decides —
            never auto-merged.
          </p>
          {conflicts.map((c) => (
            <article key={c.id} className="rounded-lg border border-border bg-card p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-medium">{c.title}</h3>
                <Badge variant={c.severity === "high" ? "destructive" : "secondary"}>
                  {c.severity} · {c.kind}
                </Badge>
              </div>
              <p className="mt-1 text-sm text-muted-foreground">{c.summary}</p>
              <div className="mt-3 grid gap-3 md:grid-cols-2">
                <div className="rounded-md border border-border p-3 text-sm">
                  <div className="font-medium">{c.left.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {c.left.kp_id} · {c.left.owner}
                  </div>
                  <p className="mt-2">{c.left.highlight}</p>
                </div>
                <div className="rounded-md border border-border p-3 text-sm">
                  <div className="font-medium">{c.right.name}</div>
                  <div className="text-xs text-muted-foreground">
                    {c.right.kp_id} · {c.right.owner}
                  </div>
                  <p className="mt-2">{c.right.highlight}</p>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {c.owner_decision_options.slice(0, 3).map((opt) => (
                  <Button
                    key={opt}
                    size="sm"
                    variant="outline"
                    disabled={busy}
                    onClick={() => void decideConflict(c, opt)}
                  >
                    {opt.replace(/_/g, " ")}
                  </Button>
                ))}
              </div>
            </article>
          ))}
          {!conflicts.length ? (
            <p className="text-sm text-muted-foreground">No conflicts detected yet.</p>
          ) : null}
        </section>
      ) : null}

      {tab === "config" ? (
        <section className="grid gap-3 md:grid-cols-2">
          {configs.map((c) => (
            <article key={c.domain} className="rounded-lg border border-border bg-card p-4">
              <div className="flex items-center justify-between">
                <h3 className="font-medium">{c.domain}</h3>
                <Badge variant="outline">v{c.version}</Badge>
              </div>
              <p className="mt-1 text-xs text-muted-foreground">Owner: {c.owner}</p>
              <p className="mt-2 text-sm">{c.boundary_guidance}</p>
              <pre className="mt-3 max-h-40 overflow-auto rounded-md bg-muted/50 p-2 text-[11px] whitespace-pre-wrap">
                {c.prompt_template}
              </pre>
              <p className="mt-2 text-[11px] text-muted-foreground">
                Components: {c.components_to_extract.join(", ")}
              </p>
            </article>
          ))}
        </section>
      ) : null}
    </div>
  );
}
