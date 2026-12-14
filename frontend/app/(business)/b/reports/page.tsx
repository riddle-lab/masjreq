"use client";

import Link from "next/link";
import { FileSpreadsheet, Layers3, MessageSquare } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { AskAboutThis, BiError, BiLoading, BiPageFrame, StatusPill } from "@/components/business";
import type { ReportsCatalog } from "@/components/business";
import { useApiData } from "@/lib/use-api";

const kindIcon = {
  bi: FileSpreadsheet,
  hybrid: Layers3,
  context: MessageSquare,
} as const;

export default function ReportsPage() {
  const { data, error, mode } = useApiData<ReportsCatalog>("/api/v1/bi/reports");

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No reports catalog"} />;

  return (
    <BiPageFrame
      title="Reports"
      description="Hybrid BI and context-intelligence packs — open a saved view or start from Ask."
      asOf={data.as_of}
      dataSource={data.data_source}
      askPrompt="Build a hybrid treasury brief from today's certified data products."
    >
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
        {data.reports.map((r) => {
          const Icon = kindIcon[r.kind] ?? FileSpreadsheet;
          return (
            <Link key={r.id} href={r.href} className="block">
              <Card className="h-full transition-transform hover:-translate-y-0.5 hover:shadow-md">
                <CardHeader className="pb-2">
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="flex items-center gap-2 text-sm">
                      <Icon className="size-4 text-[var(--chart-1)]" />
                      {r.title}
                    </CardTitle>
                    <StatusPill status={r.kind} label={r.kind} />
                  </div>
                  <CardDescription>{r.description}</CardDescription>
                </CardHeader>
                <CardContent className="space-y-1 text-[11px] text-muted-foreground">
                  <div>Owner · {r.owner}</div>
                  {r.use_case_id ? <div className="font-mono">{r.use_case_id}</div> : null}
                  {r.context_id ? <div className="font-mono">{r.context_id}</div> : null}
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Report builder hints</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap items-start justify-between gap-3">
          <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
            {data.builder_hints.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ul>
          <AskAboutThis prompt="Draft a hybrid BI + context report for today's treasury attention items." />
        </CardContent>
      </Card>
    </BiPageFrame>
  );
}
