"use client";

import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";

type DqRuleResult = {
  rule_id: string;
  name: string;
  dimension: string;
  table: string;
  layer: string;
  passed: number;
  failed: number;
  score: number;
  message: string;
};

type QualityResponse = {
  scorecard: {
    as_of: string;
    overall_score: number;
    by_dimension: Record<string, number>;
    by_layer: Record<string, number>;
    rules: DqRuleResult[];
    quarantine_counts: Record<string, number>;
    trend: { ts?: string; overall_score?: number; quarantined?: number }[];
  };
  rules: { rule_id: string; name: string; dimension: string; table: string; layer: string }[];
  quarantine_sample: {
    table: string;
    rule_id: string;
    reason: string;
    dimension: string;
  }[];
  connector_slots: { id: string; label: string; status: string; owner: string }[];
};

export function GovernanceQuality() {
  const quality = useApiData<QualityResponse>("/api/v1/lakehouse/quality");
  const card = quality.data?.scorecard;

  return (
    <div>
      <PageHeader
        title="Governance & quality"
        description="DQ rules, scorecards, quarantine issues, and connector badge slots for enterprise catalogs."
      />

      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl bg-card p-4 ring-1 ring-foreground/10">
          <div className="text-[11px] uppercase tracking-wide text-muted-foreground">
            Overall DQ
          </div>
          <div className="mt-1 text-[28px] font-semibold">
            {card?.overall_score ?? "—"}
          </div>
          <div className="text-[11px] text-muted-foreground">as of {card?.as_of || "—"}</div>
        </div>
        {Object.entries(card?.by_dimension || {}).map(([dim, score]) => (
          <div key={dim} className="rounded-xl bg-card p-4 ring-1 ring-foreground/10">
            <div className="text-[11px] uppercase tracking-wide text-muted-foreground">{dim}</div>
            <div className="mt-1 text-[24px] font-semibold">{score}</div>
          </div>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section>
          <SectionTitle>Rules catalog</SectionTitle>
          <div className="max-h-[360px] overflow-auto rounded-xl ring-1 ring-foreground/10">
            <table className="w-full text-left text-[12px]">
              <thead className="sticky top-0 bg-muted/80 text-muted-foreground">
                <tr>
                  <th className="px-3 py-2 font-medium">Rule</th>
                  <th className="px-3 py-2 font-medium">Dimension</th>
                  <th className="px-3 py-2 font-medium">Table</th>
                </tr>
              </thead>
              <tbody>
                {(quality.data?.rules || []).map((rule) => (
                  <tr key={rule.rule_id} className="border-t border-foreground/5">
                    <td className="px-3 py-2">
                      <div className="font-medium">{rule.name}</div>
                      <div className="font-mono text-[10px] text-muted-foreground">
                        {rule.rule_id}
                      </div>
                    </td>
                    <td className="px-3 py-2">
                      <Badge variant="outline">{rule.dimension}</Badge>
                    </td>
                    <td className="px-3 py-2 text-muted-foreground">{rule.table}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section>
          <SectionTitle>Scorecard results</SectionTitle>
          <div className="max-h-[360px] overflow-auto rounded-xl ring-1 ring-foreground/10">
            <table className="w-full text-left text-[12px]">
              <thead className="sticky top-0 bg-muted/80 text-muted-foreground">
                <tr>
                  <th className="px-3 py-2 font-medium">Rule</th>
                  <th className="px-3 py-2 font-medium">Pass</th>
                  <th className="px-3 py-2 font-medium">Fail</th>
                  <th className="px-3 py-2 font-medium">Score</th>
                </tr>
              </thead>
              <tbody>
                {(card?.rules || []).map((rule) => (
                  <tr key={rule.rule_id} className="border-t border-foreground/5">
                    <td className="px-3 py-2">{rule.name}</td>
                    <td className="px-3 py-2">{rule.passed}</td>
                    <td className="px-3 py-2">{rule.failed}</td>
                    <td className="px-3 py-2">
                      <Badge variant={rule.score < 1 ? "destructive" : "secondary"}>
                        {rule.score}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <section className="mt-8">
        <SectionTitle>Issues / quarantine</SectionTitle>
        <div className="mb-3 flex flex-wrap gap-2">
          {Object.entries(card?.quarantine_counts || {}).map(([table, count]) => (
            <Badge key={table} variant="outline">
              {table}: {count}
            </Badge>
          ))}
        </div>
        <ul className="space-y-2 rounded-xl bg-muted/30 p-4 ring-1 ring-foreground/10">
          {(quality.data?.quarantine_sample || []).slice(0, 15).map((item, idx) => (
            <li key={`${item.rule_id}-${idx}`} className="text-[12px]">
              <Badge variant="outline" className="mr-2">
                {item.dimension}
              </Badge>
              <span className="font-medium">{item.table}</span>
              <span className="text-muted-foreground"> — {item.reason}</span>
            </li>
          ))}
          {(quality.data?.quarantine_sample || []).length === 0 ? (
            <li className="text-[12px] text-muted-foreground">
              No open quarantine issues. Run medallion to evaluate DQ.
            </li>
          ) : null}
        </ul>
      </section>

      <section className="mt-8">
        <SectionTitle>Trend</SectionTitle>
        <div className="flex flex-wrap gap-2">
          {(card?.trend || []).map((point, idx) => (
            <div
              key={idx}
              className="rounded-lg bg-card px-3 py-2 text-[11px] ring-1 ring-foreground/10"
            >
              <div className="text-muted-foreground">{point.ts || "—"}</div>
              <div className="font-medium">DQ {point.overall_score}</div>
              <div className="text-muted-foreground">q={point.quarantined}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="mt-8">
        <SectionTitle>Enterprise connector badges (Workstream F slots)</SectionTitle>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {(quality.data?.connector_slots || []).map((slot) => (
            <div
              key={slot.id}
              className="rounded-xl border border-dashed border-foreground/20 bg-muted/20 p-4"
            >
              <div className="text-[13px] font-medium">{slot.label}</div>
              <div className="mt-1 text-[11px] text-muted-foreground">
                Simulated slot · awaiting {slot.owner}
              </div>
              <Badge variant="outline" className="mt-3">
                {slot.status}
              </Badge>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
