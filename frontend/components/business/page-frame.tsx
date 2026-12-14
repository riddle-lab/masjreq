"use client";

import type { ReactNode } from "react";
import { PageHeader } from "@/components/page-header";
import { AskAboutThis } from "./ask-about-this";
import { formatAsOf } from "./format";
import { StatusPill } from "./status-pill";
import { TrustBadgesRow } from "./trust-badges";
import type { FreshnessInfo, TrustBadge } from "./types";

export function BiPageFrame({
  title,
  description,
  asOf,
  status,
  dataSource,
  askPrompt,
  useCaseId,
  contextId,
  trust,
  freshness,
  filters,
  children,
}: {
  title: string;
  description: string;
  asOf?: string;
  status?: string;
  dataSource?: string;
  askPrompt?: string;
  useCaseId?: string;
  contextId?: string;
  trust?: TrustBadge[];
  freshness?: FreshnessInfo | null;
  filters?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="space-y-5">
      <PageHeader title={title} description={description}>
        <div className="flex flex-wrap items-center gap-2">
          {status ? <StatusPill status={status} /> : null}
          {dataSource ? (
            <StatusPill
              status={dataSource === "duckdb-gold" ? "ok" : "info"}
              label={dataSource === "duckdb-gold" ? "Gold lakehouse" : "Demo fixtures"}
            />
          ) : null}
          {asOf ? (
            <span className="text-[11px] text-muted-foreground">As of {formatAsOf(asOf)}</span>
          ) : null}
          {askPrompt ? (
            <AskAboutThis prompt={askPrompt} useCaseId={useCaseId} contextId={contextId} />
          ) : null}
        </div>
      </PageHeader>

      {filters}

      {trust && trust.length > 0 ? <TrustBadgesRow trust={trust} freshness={freshness} /> : null}

      {children}
    </div>
  );
}
