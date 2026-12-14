import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import { formatMetric } from "./format";
import { StatusPill } from "./status-pill";
import type { DashboardTile, MetricValue } from "./types";

export function MetricStat({ metric, emphasize }: { metric: MetricValue; emphasize?: boolean }) {
  return (
    <div>
      <div className="text-[11px] text-muted-foreground">{metric.label}</div>
      <div
        className={cn(
          "mt-0.5 font-semibold tracking-tight tabular-nums",
          emphasize ? "text-2xl" : "text-base",
        )}
      >
        {formatMetric(metric.value, metric.unit, metric.currency)}
      </div>
    </div>
  );
}

export function KpiTile({ tile }: { tile: DashboardTile }) {
  const body = (
    <Card
      className={cn(
        "h-full transition-[box-shadow,transform] hover:-translate-y-0.5 hover:shadow-md",
        tile.status === "amber" && "ring-[color-mix(in_oklch,var(--status-watch),transparent_55%)]",
        tile.status === "breach" && "ring-[color-mix(in_oklch,var(--status-bad),transparent_55%)]",
      )}
    >
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-2">
          <div>
            <CardTitle className="text-sm">{tile.title}</CardTitle>
            {tile.subtitle ? <CardDescription>{tile.subtitle}</CardDescription> : null}
          </div>
          <div className="flex items-center gap-1">
            <StatusPill status={tile.status} />
            {tile.href ? <ArrowUpRight className="size-3.5 text-muted-foreground" /> : null}
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        <MetricStat metric={tile.primary_metric} emphasize />
        {tile.delta_label ? (
          <p className="text-[11px] leading-snug text-muted-foreground">{tile.delta_label}</p>
        ) : null}
        {tile.secondary_metrics && tile.secondary_metrics.length > 0 ? (
          <div className="grid grid-cols-2 gap-3 border-t border-border/60 pt-3">
            {tile.secondary_metrics.map((m) => (
              <MetricStat key={m.id} metric={m} />
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );

  if (!tile.href) return body;
  return (
    <Link href={tile.href} className="block focus-visible:outline-none">
      {body}
    </Link>
  );
}

export function HeadlineStrip({ metrics }: { metrics: MetricValue[] }) {
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
      {metrics.map((m) => (
        <div
          key={m.id}
          className="rounded-xl border border-border/70 bg-card px-3 py-2.5 shadow-xs"
        >
          <MetricStat metric={m} />
        </div>
      ))}
    </div>
  );
}
