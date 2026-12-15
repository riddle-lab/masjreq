"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  AlertsList,
  BiDataTable,
  BiError,
  BiLoading,
  BiPageFrame,
  DecisionCard,
  FilterBar,
  GroupedBarChart,
  MetricStat,
  ProblemResultStrip,
  downloadCsv,
  problemStripForUseCase,
} from "@/components/business";
import type { UseCaseDashboard } from "@/components/business";
import { useApiData } from "@/lib/use-api";

export default function FundingPage() {
  const { data, error, mode } = useApiData<UseCaseDashboard>(
    "/api/v1/bi/use-cases/UC-FUNDING-LIQUIDITY",
  );

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No funding payload"} />;

  const strip = problemStripForUseCase("UC-FUNDING-LIQUIDITY");
  const placement = data.cards.placement as {
    title: string;
    question: string;
    decision: string;
    summary: string;
    kp_ids: string[];
    dp_ids: string[];
    lcr_vs_buffer?: string;
    suggested_deals?: { type: string; ccy: string; amount: string; tenor: string }[];
  };

  return (
    <BiPageFrame
      title="Funding & liquidity"
      description="Cash/nostro positions, maturity ladder, LCR/NSFR/HQLA and placement recommendation."
      asOf={data.as_of}
      status={data.status}
      dataSource={data.data_source}
      askPrompt={data.ask_prompt}
      useCaseId={data.use_case_id}
      contextId={data.context_id}
      trust={data.trust}
      freshness={data.freshness}
      filters={
        <FilterBar
          options={data.filters}
          onExport={() => downloadCsv("funding-nostros.csv", data.tables.nostros ?? [])}
        />
      }
    >
      {strip ? <ProblemResultStrip items={[strip]} compact /> : null}

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {data.metrics.map((m) => (
          <Card key={m.id} size="sm">
            <CardContent className="pt-4">
              <MetricStat metric={m} emphasize />
            </CardContent>
          </Card>
        ))}
      </div>

      <DecisionCard
        title={placement.title}
        question={placement.question}
        decision={placement.decision}
        summary={placement.summary}
        kpIds={placement.kp_ids}
        dpIds={placement.dp_ids}
        useCaseId={data.use_case_id}
        contextId={data.context_id}
        drawerTitle="Placement recommendation"
        metrics={[
          ...(placement.lcr_vs_buffer
            ? [{ label: "LCR vs buffer", value: placement.lcr_vs_buffer.replaceAll("_", " ") }]
            : []),
          ...(placement.suggested_deals ?? []).map((d) => ({
            label: `${d.type} · ${d.tenor}`,
            value: `${d.ccy} ${d.amount}`,
          })),
        ]}
      />

      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-sm">Maturity ladder</CardTitle>
        </CardHeader>
        <CardContent>
          <GroupedBarChart points={data.series} seriesNames={["AED ladder", "EUR ladder"]} height={260} />
        </CardContent>
      </Card>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <BiDataTable rows={data.tables.nostros ?? []} caption="Nostro positions" />
          <BiDataTable rows={data.tables.gaps ?? []} caption="Funding gaps" />
        </div>
        <AlertsList alerts={data.alerts} />
      </div>
    </BiPageFrame>
  );
}
