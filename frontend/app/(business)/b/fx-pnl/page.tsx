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
  MetricStat,
  ProblemResultStrip,
  SimpleBarChart,
  WaterfallChart,
  downloadCsv,
  problemStripForUseCase,
} from "@/components/business";
import type { UseCaseDashboard } from "@/components/business";
import { useApiData } from "@/lib/use-api";

export default function FxPnlPage() {
  const { data, error, mode } = useApiData<UseCaseDashboard>(
    "/api/v1/bi/use-cases/UC-FX-DAILY-PNL",
  );

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No FX PnL payload"} />;

  const strip = problemStripForUseCase("UC-FX-DAILY-PNL");
  const explain = data.cards.explain_move as {
    title: string;
    question: string;
    summary: string;
    kp_ids: string[];
    daily_pnl_aed: string;
    recon_status: string;
    attribution: Record<string, string>;
    double_count_trade_ids?: string[];
    valuation_run_id?: string;
  };

  return (
    <BiPageFrame
      title="FX PnL"
      description="Daily realized/unrealized PnL, attribution, blotter, reconciliation and currency exposure."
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
          onExport={() => downloadCsv("fx-blotter.csv", data.tables.blotter ?? [])}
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
        title={explain.title}
        question={explain.question}
        decision={explain.recon_status}
        summary={explain.summary}
        kpIds={explain.kp_ids}
        useCaseId={data.use_case_id}
        contextId={data.context_id}
        drawerTitle="Explain the move"
        metrics={[
          { label: "Daily PnL", value: `AED ${explain.daily_pnl_aed}` },
          { label: "Realized", value: `AED ${explain.attribution.realized}` },
          {
            label: "Unrealized MTM",
            value: `AED ${explain.attribution.unrealized_mtm_change}`,
          },
          { label: "Carry", value: `AED ${explain.attribution.carry}` },
          ...(explain.valuation_run_id
            ? [{ label: "Valuation run", value: explain.valuation_run_id }]
            : []),
        ]}
        extra={
          explain.double_count_trade_ids?.length ? (
            <p className="text-[11px] text-muted-foreground">
              Double-count suspects: {explain.double_count_trade_ids.join(", ")}
            </p>
          ) : null
        }
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Explain-the-move waterfall</CardTitle>
          </CardHeader>
          <CardContent>
            <WaterfallChart points={data.series} />
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Attribution by desk</CardTitle>
          </CardHeader>
          <CardContent>
            <SimpleBarChart points={data.series} seriesName="by_desk" horizontal />
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">By currency pair</CardTitle>
          </CardHeader>
          <CardContent>
            <SimpleBarChart points={data.series} seriesName="by_pair" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Exposure by currency</CardTitle>
          </CardHeader>
          <CardContent>
            <SimpleBarChart points={data.series} seriesName="ccy_exposure" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <BiDataTable rows={data.tables.blotter ?? []} caption="Trades blotter" />
          <BiDataTable rows={data.tables.attribution ?? []} caption="Attribution pack" />
          <BiDataTable rows={data.tables.recon ?? []} caption="Reconciliation status" />
        </div>
        <AlertsList alerts={data.alerts} />
      </div>
    </BiPageFrame>
  );
}
