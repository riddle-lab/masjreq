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
  TrendAreaChart,
  downloadCsv,
  problemStripForUseCase,
} from "@/components/business";
import type { UseCaseDashboard } from "@/components/business";
import { useApiData } from "@/lib/use-api";

export default function CounterpartyLimitsPage() {
  const { data, error, mode } = useApiData<UseCaseDashboard>(
    "/api/v1/bi/use-cases/UC-CPTY-LIMIT",
  );

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No counterparty payload"} />;

  const strip = problemStripForUseCase("UC-CPTY-LIMIT");
  const precheck = data.cards.precheck as {
    title: string;
    question: string;
    decision: string;
    summary: string;
    proposed: string;
    projected_util: string;
    exposure_after_aed: string;
    headroom_aed: string;
    kp_ids: string[];
    dp_ids: string[];
    duplicate_raw_ids?: string[];
    usd_aed?: string;
  };

  return (
    <BiPageFrame
      title="Counterparty limits"
      description="Exposure by counterparty, utilisation vs limit, headroom, breaches and CSA status."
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
          onExport={() =>
            downloadCsv("counterparty-limits.csv", data.tables.counterparties ?? [])
          }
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
        title={precheck.title}
        question={precheck.question}
        decision={precheck.decision}
        summary={precheck.summary}
        kpIds={precheck.kp_ids}
        dpIds={precheck.dp_ids}
        useCaseId={data.use_case_id}
        contextId={data.context_id}
        drawerTitle="New-deal pre-check"
        metrics={[
          { label: "Proposed", value: precheck.proposed },
          { label: "Projected util", value: `${(Number(precheck.projected_util) * 100).toFixed(2)}%` },
          { label: "Exposure after", value: `AED ${precheck.exposure_after_aed}` },
          { label: "Headroom", value: `AED ${precheck.headroom_aed}` },
          ...(precheck.usd_aed ? [{ label: "USD/AED", value: precheck.usd_aed }] : []),
        ]}
        extra={
          precheck.duplicate_raw_ids?.length ? (
            <p className="text-[11px] text-muted-foreground">
              Source aliases to reconcile: {precheck.duplicate_raw_ids.join(", ")}
            </p>
          ) : null
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Exposure vs limit</CardTitle>
          </CardHeader>
          <CardContent>
            <GroupedBarChart points={data.series} seriesNames={["exposure", "limit"]} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Bank X utilisation trend</CardTitle>
          </CardHeader>
          <CardContent>
            <TrendAreaChart points={data.series} seriesName="utilisation" color="var(--chart-3)" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <BiDataTable rows={data.tables.counterparties ?? []} caption="Counterparties" />
          <BiDataTable rows={data.tables.collateral ?? []} caption="Collateral / CSA" />
          <BiDataTable rows={data.tables.early_warnings ?? []} caption="Early warnings" />
        </div>
        <AlertsList alerts={data.alerts} />
      </div>
    </BiPageFrame>
  );
}
