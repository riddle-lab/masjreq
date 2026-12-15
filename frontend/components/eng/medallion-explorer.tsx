"use client";

import { useMemo, useState } from "react";
import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

type TableInfo = {
  name: string;
  layer: string;
  version: number;
  row_count: number;
  columns: string[];
  source_system?: string | null;
  updated_at?: string | null;
  dq_score?: number | null;
};

type TablePreview = {
  name: string;
  layer: string;
  version: number;
  columns: string[];
  rows: Record<string, unknown>[];
};

type QuarantineRow = {
  table: string;
  rule_id: string;
  reason: string;
  dimension: string;
  row_payload?: Record<string, unknown>;
};

type LakeStatus = {
  layers: Record<string, { table_count: number; row_count: number }>;
  last_run?: { run_id: string; status: string; started_at: string } | null;
};

const LAYERS = ["bronze", "silver", "gold", "quarantine"] as const;

const BANK_X_TRACE = [
  {
    label: "Bronze · Flexcube CUST_8821",
    layer: "bronze" as const,
    table: "flexcube__customer_master",
    highlight: "CUST_8821",
  },
  {
    label: "Bronze · MT5 BX_DXB",
    layer: "bronze" as const,
    table: "metatrader5__fx_trades",
    highlight: "BX_DXB",
  },
  {
    label: "Bronze · FMC BNKX",
    layer: "bronze" as const,
    table: "finmechanics_fmc__deals",
    highlight: "BNKX",
  },
  {
    label: "Silver · golden counterparty",
    layer: "silver" as const,
    table: "counterparty_golden",
    highlight: "CPTY-BANKX-001",
  },
  {
    label: "Gold · limit master",
    layer: "gold" as const,
    table: "dp_limit_master",
    highlight: "CPTY-BANKX-001",
  },
  {
    label: "Gold · trade positions",
    layer: "gold" as const,
    table: "dp_trade_positions",
    highlight: "CPTY-BANKX-001",
  },
] as const;

function rowMentions(row: Record<string, unknown>, needle: string): boolean {
  const n = needle.toLowerCase();
  return Object.values(row).some((v) => String(v ?? "").toLowerCase().includes(n));
}

function quarantineHero(q: QuarantineRow): boolean {
  const blob = `${q.table} ${q.reason} ${JSON.stringify(q.row_payload ?? {})}`.toLowerCase();
  return (
    blob.includes("hero-fxswap") ||
    blob.includes("eur/aed") ||
    blob.includes("duplicate") ||
    blob.includes("bankx") ||
    blob.includes("cpty-bankx") ||
    blob.includes("fmc-fxs") ||
    blob.includes("mt5-991002")
  );
}

export function MedallionExplorer() {
  const status = useApiData<LakeStatus>("/api/v1/lakehouse/status");
  const [layer, setLayer] = useState<(typeof LAYERS)[number]>("bronze");
  const tables = useApiData<TableInfo[]>(`/api/v1/lakehouse/tables?layer=${layer}`);
  const quarantine = useApiData<QuarantineRow[]>("/api/v1/lakehouse/quarantine?limit=100");
  const [selected, setSelected] = useState<string | null>(null);
  const [traceHighlight, setTraceHighlight] = useState<string | null>(null);
  const [heroQuarantineOnly, setHeroQuarantineOnly] = useState(false);

  const previewPath = useMemo(() => {
    if (!selected) return null;
    return `/api/v1/lakehouse/tables/${selected}/preview?layer=${layer}&limit=40`;
  }, [selected, layer]);
  const preview = useApiData<TablePreview>(previewPath);

  const previewRows = useMemo(() => {
    const rows = preview.data?.rows || [];
    if (!traceHighlight) return rows;
    const matched = rows.filter((r) => rowMentions(r, traceHighlight));
    return matched.length ? matched : rows;
  }, [preview.data, traceHighlight]);

  const quarantineRows = useMemo(() => {
    const rows = quarantine.data || [];
    if (!heroQuarantineOnly) return rows.slice(0, 20);
    const filtered = rows.filter(quarantineHero);
    return (filtered.length ? filtered : rows).slice(0, 20);
  }, [quarantine.data, heroQuarantineOnly]);

  function applyTrace(step: (typeof BANK_X_TRACE)[number]) {
    setLayer(step.layer);
    setSelected(step.table);
    setTraceHighlight(step.highlight);
    if (step.highlight.includes("FXSWAP") || step.highlight.includes("BNKX")) {
      setHeroQuarantineOnly(true);
    }
  }

  return (
    <div>
      <PageHeader
        title="Medallion"
        description="Browse Bronze → Silver → Gold tables with row counts, versions, and DQ signals. Use the Bank X trace to walk unharmonized IDs to the golden counterparty."
      />

      <div className="mb-4 rounded-xl border border-foreground/10 bg-card p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[12px] font-medium">Bank X ID trace</p>
            <p className="text-[11px] text-muted-foreground">
              CUST_8821 · BX_DXB · BNKX → CPTY-BANKX-001 · quarantine duplicates
            </p>
          </div>
          <Button
            size="sm"
            variant={heroQuarantineOnly ? "default" : "outline"}
            onClick={() => {
              setHeroQuarantineOnly(true);
              setLayer("bronze");
              setSelected("finmechanics_fmc__deals");
              setTraceHighlight("BNKX");
            }}
          >
            Focus hero quarantine
          </Button>
        </div>
        <div className="mt-3 flex flex-wrap gap-1.5">
          {BANK_X_TRACE.map((step) => (
            <Button
              key={step.label}
              size="sm"
              variant={selected === step.table && layer === step.layer ? "default" : "secondary"}
              onClick={() => applyTrace(step)}
            >
              {step.label}
            </Button>
          ))}
        </div>
      </div>

      <div className="mb-5 grid grid-cols-2 gap-2 md:grid-cols-4">
        {LAYERS.map((name) => {
          const stats = status.data?.layers?.[name];
          const active = layer === name;
          return (
            <button
              key={name}
              type="button"
              onClick={() => {
                setLayer(name);
                setSelected(null);
                setTraceHighlight(null);
              }}
              className={`rounded-xl p-3 text-left ring-1 transition ${
                active
                  ? "bg-foreground text-background ring-foreground"
                  : "bg-card ring-foreground/10 hover:bg-muted/40"
              }`}
            >
              <div className="text-[11px] uppercase tracking-wide opacity-70">{name}</div>
              <div className="mt-1 text-[20px] font-semibold">{stats?.table_count ?? "—"}</div>
              <div className="text-[11px] opacity-70">{stats?.row_count ?? 0} rows</div>
            </button>
          );
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-[0.95fr_1.05fr]">
        <section>
          <SectionTitle>{layer} tables</SectionTitle>
          <div className="max-h-[480px] overflow-auto rounded-xl ring-1 ring-foreground/10">
            <table className="w-full text-left text-[12px]">
              <thead className="sticky top-0 bg-muted/80 text-muted-foreground backdrop-blur">
                <tr>
                  <th className="px-3 py-2 font-medium">Table</th>
                  <th className="px-3 py-2 font-medium">Rows</th>
                  <th className="px-3 py-2 font-medium">Ver</th>
                  <th className="px-3 py-2 font-medium">DQ</th>
                </tr>
              </thead>
              <tbody>
                {(tables.data || []).map((t) => (
                  <tr
                    key={t.name}
                    className={`cursor-pointer border-t border-foreground/5 ${
                      selected === t.name ? "bg-muted/50" : "hover:bg-muted/30"
                    }`}
                    onClick={() => {
                      setSelected(t.name);
                      setTraceHighlight(null);
                    }}
                  >
                    <td className="px-3 py-2 font-medium">{t.name}</td>
                    <td className="px-3 py-2 text-muted-foreground">{t.row_count}</td>
                    <td className="px-3 py-2 text-muted-foreground">v{t.version}</td>
                    <td className="px-3 py-2">
                      {t.dq_score != null ? (
                        <Badge variant="secondary">{t.dq_score}</Badge>
                      ) : (
                        "—"
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section>
          <SectionTitle>
            Preview {selected ? `· ${layer}.${selected}` : ""}
            {traceHighlight ? (
              <span className="ml-2 text-[11px] font-normal text-muted-foreground">
                filter {traceHighlight}
              </span>
            ) : null}
          </SectionTitle>
          {!selected ? (
            <p className="text-[12px] text-muted-foreground">Select a table to preview rows.</p>
          ) : (
            <div className="overflow-auto rounded-xl ring-1 ring-foreground/10">
              <table className="w-full min-w-[640px] text-left text-[11px]">
                <thead className="bg-muted/50 text-muted-foreground">
                  <tr>
                    {(preview.data?.columns || []).slice(0, 8).map((col) => (
                      <th key={col} className="px-2 py-2 font-medium">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {previewRows.map((row, idx) => (
                    <tr
                      key={idx}
                      className={`border-t border-foreground/5 ${
                        traceHighlight && rowMentions(row, traceHighlight)
                          ? "bg-amber-500/10"
                          : ""
                      }`}
                    >
                      {(preview.data?.columns || []).slice(0, 8).map((col) => (
                        <td key={col} className="max-w-[160px] truncate px-2 py-1.5">
                          {String(row[col] ?? "")}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="mt-6">
            <SectionTitle>
              Quarantine explorer
              {heroQuarantineOnly ? (
                <span className="ml-2 text-[11px] font-normal text-muted-foreground">
                  hero filter on
                </span>
              ) : null}
            </SectionTitle>
            <div className="max-h-[220px] overflow-auto rounded-xl bg-muted/30 p-3 ring-1 ring-foreground/10">
              {quarantineRows.length === 0 ? (
                <p className="text-[12px] text-muted-foreground">
                  No quarantined rows yet — run the pipeline to populate DQ rejects.
                </p>
              ) : (
                <ul className="space-y-2">
                  {quarantineRows.map((q, i) => (
                    <li key={`${q.rule_id}-${i}`} className="text-[12px]">
                      <Badge variant="outline" className="mr-2">
                        {q.dimension}
                      </Badge>
                      <span className="font-medium">{q.table}</span>
                      <span className="text-muted-foreground"> — {q.reason}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  tables.reload();
                  quarantine.reload();
                  status.reload();
                }}
              >
                Refresh
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setHeroQuarantineOnly((v) => !v)}
              >
                {heroQuarantineOnly ? "Show all quarantine" : "Hero quarantine only"}
              </Button>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
