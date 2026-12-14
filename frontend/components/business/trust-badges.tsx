import { BadgeCheck, Shield } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusPill } from "./status-pill";
import { formatMetric } from "./format";
import type { FreshnessInfo, TrustBadge } from "./types";

export function TrustBadgesRow({
  trust,
  freshness,
}: {
  trust: TrustBadge[];
  freshness?: FreshnessInfo | null;
}) {
  return (
    <Card size="sm" className="bg-card/80">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Shield className="size-4 text-[var(--chart-1)]" />
          Data trust
          {freshness ? (
            <span className="ml-auto flex items-center gap-2 font-normal text-muted-foreground">
              <StatusPill status={freshness.status} label={`${freshness.status} · ${freshness.lag_minutes}m lag`} />
              <span className="hidden text-[11px] sm:inline">{freshness.source_label}</span>
            </span>
          ) : null}
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-wrap gap-2">
        {trust.map((t) => (
          <div
            key={t.dp_id}
            className="flex min-w-[180px] flex-1 items-start gap-2 rounded-lg border border-border/70 bg-background/60 px-3 py-2"
          >
            <BadgeCheck className="mt-0.5 size-3.5 shrink-0 text-[var(--status-good)]" />
            <div className="min-w-0">
              <div className="truncate text-xs font-medium">{t.name}</div>
              <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[10px] text-muted-foreground">
                <StatusPill status={t.certification} />
                <span>DQ {formatMetric(t.quality_score, "ratio")}</span>
                {t.context_name ? <span className="truncate">· {t.context_name}</span> : null}
              </div>
              <div className="mt-0.5 font-mono text-[10px] text-muted-foreground">{t.dp_id}</div>
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
