"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { apiPostJson } from "@/lib/api";
import { useApiData } from "@/lib/use-api";

type ContextSummary = {
  id: string;
  name: string;
  domain: string;
  status: string;
  version: string;
  owner: string;
  purpose?: string;
  impact_flag?: string | null;
  intents?: { id: string; name: string }[];
  kp_refs?: { id: string }[];
  dp_refs?: { id: string }[];
};

const STEPS = ["DEFINE", "SELECT", "BIND", "DERIVE", "VALIDATE", "REVIEW", "PUBLISH"] as const;

export default function ContextsPage() {
  const { data, error, reload, mode } = useApiData<{ contexts: ContextSummary[] }>(
    "/api/v1/contexts/",
  );
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const contexts = data?.contexts ?? [];
  const published = useMemo(
    () => contexts.filter((c) => c.status === "published").length,
    [contexts],
  );

  async function createDraft() {
    setCreating(true);
    setCreateError(null);
    const result = await apiPostJson<ContextSummary>("/api/v1/contexts/", {
      name: "New treasury context",
      domain: "treasury",
      business_unit: "Treasury",
      owner: "Treasury Risk",
      steward: "Governance Lead",
      purpose: "Draft context — complete DEFINE → PUBLISH journey",
      authorized_groups: ["treasury", "business", "context_editors"],
    });
    setCreating(false);
    if (!result.ok) {
      setCreateError(result.detail);
      return;
    }
    reload();
    window.location.href = `/e/contexts/${result.data.id}`;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Context engineering"
        description="Build governed business contexts: intents, KPs, DPs, bindings and formulas — then publish an immutable version for chat runtime."
      >
        <Button onClick={() => void createDraft()} disabled={creating}>
          {creating ? "Creating…" : "New context draft"}
        </Button>
      </PageHeader>

      <div className="flex flex-wrap gap-2 text-[11px] text-muted-foreground">
        {STEPS.map((step, idx) => (
          <span key={step} className="inline-flex items-center gap-1">
            <span className="rounded-md border border-border bg-card px-2 py-1 font-medium text-foreground">
              {step}
            </span>
            {idx < STEPS.length - 1 ? <span aria-hidden>→</span> : null}
          </span>
        ))}
      </div>

      {createError ? (
        <p className="text-sm text-destructive">{createError}</p>
      ) : null}
      {error ? (
        <p className="text-sm text-destructive">API: {error}</p>
      ) : null}

      <div className="grid gap-3 sm:grid-cols-3">
        <Stat label="Contexts" value={String(contexts.length)} />
        <Stat label="Published" value={String(published)} />
        <Stat label="API" value={mode} />
      </div>

      <section>
        <SectionTitle>Context catalog</SectionTitle>
        <div className="overflow-hidden rounded-lg border border-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border bg-muted/40 text-[11px] uppercase tracking-wide text-muted-foreground">
              <tr>
                <th className="px-3 py-2 font-medium">Name</th>
                <th className="px-3 py-2 font-medium">Status</th>
                <th className="px-3 py-2 font-medium">Version</th>
                <th className="px-3 py-2 font-medium">KPs / DPs</th>
                <th className="px-3 py-2 font-medium">Owner</th>
              </tr>
            </thead>
            <tbody>
              {contexts.map((ctx) => (
                <tr key={ctx.id} className="border-b border-border/70 last:border-0">
                  <td className="px-3 py-2.5">
                    <Link
                      href={`/e/contexts/${ctx.id}`}
                      className="font-medium text-foreground underline-offset-2 hover:underline"
                    >
                      {ctx.name}
                    </Link>
                    <div className="text-[11px] text-muted-foreground">{ctx.id}</div>
                    {ctx.impact_flag ? (
                      <div className="mt-1 text-[11px] text-amber-700 dark:text-amber-300">
                        {ctx.impact_flag}
                      </div>
                    ) : null}
                  </td>
                  <td className="px-3 py-2.5">
                    <Badge variant={ctx.status === "published" ? "default" : "outline"}>
                      {ctx.status}
                    </Badge>
                  </td>
                  <td className="px-3 py-2.5 text-muted-foreground">v{ctx.version}</td>
                  <td className="px-3 py-2.5 text-muted-foreground">
                    {ctx.kp_refs?.length ?? 0} / {ctx.dp_refs?.length ?? 0}
                  </td>
                  <td className="px-3 py-2.5 text-muted-foreground">{ctx.owner}</td>
                </tr>
              ))}
              {!contexts.length ? (
                <tr>
                  <td colSpan={5} className="px-3 py-6 text-center text-muted-foreground">
                    No contexts yet — seed runs on first API access, or create a draft.
                  </td>
                </tr>
              ) : null}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-border bg-card px-3 py-3">
      <div className="text-[11px] text-muted-foreground">{label}</div>
      <div className="mt-1 text-xl font-semibold tracking-tight">{value}</div>
    </div>
  );
}
