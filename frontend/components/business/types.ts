/** BI API shapes consumed by Business persona pages (Workstream E). */

export type MetricValue = {
  id: string;
  label: string;
  value: string;
  unit: string;
  currency?: string | null;
  as_of?: string | null;
  dp_id?: string | null;
  formula_id?: string | null;
};

export type SeriesPoint = {
  t: string;
  value: string;
  series?: string | null;
  label?: string | null;
};

export type TrustBadge = {
  dp_id: string;
  name: string;
  certification: "certified" | "provisional" | "draft";
  quality_score: string;
  context_id?: string | null;
  context_name?: string | null;
  owner?: string | null;
};

export type FreshnessInfo = {
  as_of: string;
  last_refresh: string;
  lag_minutes: number;
  source_label: string;
  status: "fresh" | "aging" | "stale";
};

export type AlertItem = {
  id: string;
  severity: "info" | "amber" | "breach";
  title: string;
  detail: string;
  href?: string | null;
  use_case_id?: string | null;
};

export type DashboardTile = {
  use_case_id: string;
  title: string;
  primary_metric: MetricValue;
  status: string;
  href: string;
  subtitle?: string | null;
  delta_label?: string | null;
  secondary_metrics?: MetricValue[];
};

export type TodayDashboard = {
  as_of: string;
  tiles: DashboardTile[];
  headline_metrics: MetricValue[];
  trends: SeriesPoint[];
  alerts: AlertItem[];
  trust: TrustBadge[];
  freshness: FreshnessInfo | null;
  data_source: "fixture" | "duckdb-gold";
  narrative: string;
};

export type FilterOptions = {
  dates: string[];
  desks: string[];
  currencies: string[];
  counterparties: string[];
};

export type UseCaseDashboard = {
  use_case_id: string;
  title: string;
  as_of: string;
  context_id: string;
  status: "ok" | "amber" | "breach";
  data_source: "fixture" | "duckdb-gold";
  metrics: MetricValue[];
  series: SeriesPoint[];
  tables: Record<string, Record<string, unknown>[]>;
  cards: Record<string, unknown>;
  alerts: AlertItem[];
  trust: TrustBadge[];
  freshness: FreshnessInfo | null;
  filters: FilterOptions;
  ask_prompt: string;
};

export type SavedReport = {
  id: string;
  title: string;
  description: string;
  use_case_id?: string | null;
  context_id?: string | null;
  kind: "bi" | "hybrid" | "context";
  href: string;
  updated_at: string;
  owner: string;
};

export type ReportsCatalog = {
  as_of: string;
  data_source: "fixture" | "duckdb-gold";
  reports: SavedReport[];
  builder_hints: string[];
};
