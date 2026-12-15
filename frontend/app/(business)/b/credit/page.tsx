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
  downloadCsv,
  problemStripForUseCase,
} from "@/components/business";
import type { UseCaseDashboard } from "@/components/business";
import { useApiData } from "@/lib/use-api";

export default function CreditPage() {
  const { data, error, mode } = useApiData<UseCaseDashboard>(
    "/api/v1/bi/use-cases/UC-CREDIT-DECISION",
  );

  if (!data && mode === "offline" && !error) return <BiLoading />;
  if (!data) return <BiError message={error ?? "No credit payload"} />;

  const strip = problemStripForUseCase("UC-CREDIT-DECISION");
  const explain = data.cards.explain_decision as {
    app_id: string;
    customer_id: string;
    decision: string;
    question: string;
    summary: string;
    kp_ids: string[];
    metrics: { label: string; value: string }[];
  };

  return (
    <BiPageFrame
      title="Credit decisions"
      description="Pipeline, decision outcomes, policy rule hits, exceptions and explain-a-decision."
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
          onExport={() => downloadCsv("credit-pipeline.csv", data.tables.pipeline ?? [])}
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
        title={`Decision · ${explain.app_id}`}
        question={explain.question}
        decision={explain.decision}
        summary={explain.summary}
        kpIds={explain.kp_ids}
        metrics={explain.metrics}
        useCaseId={data.use_case_id}
        contextId={data.context_id}
        drawerTitle="Explain a decision"
      />

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">7-day outcomes</CardTitle>
          </CardHeader>
          <CardContent>
            <SimpleBarChart points={data.series} seriesName="7d outcomes" />
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm">Decisions this week</CardTitle>
          </CardHeader>
          <CardContent>
            <SimpleBarChart points={data.series} seriesName="decisions" />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <BiDataTable rows={data.tables.pipeline ?? []} caption="Pipeline" />
          <BiDataTable rows={data.tables.policy_hits ?? []} caption="Policy rule hits" />
          <BiDataTable rows={data.tables.exceptions ?? []} caption="Exceptions queue" />
        </div>
        <AlertsList alerts={data.alerts} />
      </div>
    </BiPageFrame>
  );
}
