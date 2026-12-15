"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  AlertsList,
  BiError,
  BiLoading,
  BiPageFrame,
  HeadlineStrip,
  KpiTile,
  ProblemResultStrip,
  TrendLineChart,
} from "@/components/business";
import type { TodayDashboard } from "@/components/business";
import { useApiData } from "@/lib/use-api";

export default function TodayPage() {
  const { data, error, mode } = useApiData<TodayDashboard>("/api/v1/bi/today");

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No dashboard payload"} />;

  return (
    <BiPageFrame
      title="Today"
      description={
        data.narrative ||
        "Cross-use-case treasury KPIs for the Mashreq demo — limits, credit, funding, FX PnL."
      }
      asOf={data.as_of}
      dataSource={data.data_source}
      askPrompt="What needs my attention across treasury use cases today?"
      useCaseId="UC-CPTY-LIMIT"
      contextId="CTX-CPTY-LIMIT-001"
      trust={data.trust}
      freshness={data.freshness}
    >
      <ProblemResultStrip />

      <HeadlineStrip metrics={data.headline_metrics} />

      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {data.tiles.map((tile) => (
          <KpiTile key={tile.use_case_id} tile={tile} />
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Trends · 7 days</CardTitle>
          </CardHeader>
          <CardContent>
            <TrendLineChart
              points={data.trends}
              seriesNames={["Bank X utilisation", "FX daily PnL", "AED nostro"]}
              height={260}
            />
          </CardContent>
        </Card>
        <AlertsList alerts={data.alerts} title="Attention" />
      </div>
    </BiPageFrame>
  );
}
