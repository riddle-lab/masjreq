"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

type LineageNode = { kind?: string; id?: string; label?: string };
type LineageEdge = {
  source?: string;
  target?: string;
  relation?: string;
  from?: string;
  to?: string;
};
type LineageGraph = {
  nodes?: LineageNode[];
  edges?: LineageEdge[];
  events?: { action?: string; job?: string; ts?: string }[];
  ref?: string;
};

type ProductDetail = {
  id: string;
  name: string;
  certification?: string;
  lineage?: LineageGraph;
  preview?: Record<string, unknown>[];
};

const DEFAULT_REFS = [
  { label: "DP-LIMIT-MASTER", ref: "gold.dp_limit_master", dp: "DP-LIMIT-MASTER" },
  { label: "DP-TRADE-POSITIONS", ref: "gold.dp_trade_positions", dp: "DP-TRADE-POSITIONS" },
  { label: "DP-FX-DAILY-PNL", ref: "gold.dp_fx_daily_pnl", dp: "DP-FX-DAILY-PNL" },
] as const;

function nodeId(n: LineageNode, idx: number): string {
  return n.id || n.label || `node-${idx}`;
}

function edgeEnds(e: LineageEdge): { from: string; to: string; relation: string } {
  return {
    from: String(e.source ?? e.from ?? ""),
    to: String(e.target ?? e.to ?? ""),
    relation: String(e.relation ?? "feeds"),
  };
}

export function LineageExplorer() {
  const [selected, setSelected] = useState<(typeof DEFAULT_REFS)[number]>(DEFAULT_REFS[0]);
  const lineage = useApiData<LineageGraph>(
    `/api/v1/lakehouse/lineage?ref=${encodeURIComponent(selected.ref)}`,
  );
  const product = useApiData<ProductDetail>(
    `/api/v1/lakehouse/data-products/${selected.dp}`,
  );

  const graph = useMemo(() => {
    const fromQuery = lineage.data;
    const fromProduct = product.data?.lineage;
    const nodes = fromQuery?.nodes?.length
      ? fromQuery.nodes
      : fromProduct?.nodes || [];
    const edges = fromQuery?.edges?.length
      ? fromQuery.edges
      : fromProduct?.edges || [];
    const events = fromQuery?.events || [];
    return { nodes, edges, events };
  }, [lineage.data, product.data]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Lineage"
        description="Lake lineage recorded by the last Bronze → Silver → Gold run-all. Default view is the Bank X limit / positions path — not a new catalog product."
      />

      <div className="flex flex-wrap gap-2">
        {DEFAULT_REFS.map((item) => (
          <Button
            key={item.dp}
            size="sm"
            variant={selected.dp === item.dp ? "default" : "outline"}
            onClick={() => setSelected(item)}
          >
            {item.label}
          </Button>
        ))}
        <Button size="sm" variant="secondary" render={<Link href="/e/medallion" />}>
          Medallion Bank X trace
        </Button>
      </div>

      <div className="rounded-xl border border-foreground/10 bg-card p-4 text-[12px]">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="outline">{selected.ref}</Badge>
          {product.data?.name ? (
            <span className="font-medium">{product.data.name}</span>
          ) : null}
          {product.data?.certification ? (
            <Badge variant="secondary">{product.data.certification}</Badge>
          ) : null}
        </div>
        {(lineage.error || product.error) && (
          <p className="mt-2 text-amber-700">
            {lineage.error || product.error}
          </p>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section>
          <SectionTitle>Nodes</SectionTitle>
          <ul className="max-h-[360px] space-y-1.5 overflow-auto rounded-xl ring-1 ring-foreground/10 p-3 text-[12px]">
            {graph.nodes.length === 0 ? (
              <li className="text-muted-foreground">
                No lineage nodes for this ref yet — run the lakehouse pipeline.
              </li>
            ) : (
              graph.nodes.map((n, i) => (
                <li key={nodeId(n, i)} className="flex items-center gap-2">
                  <Badge variant="outline">{n.kind || "node"}</Badge>
                  <span className="font-mono text-[11px]">{nodeId(n, i)}</span>
                </li>
              ))
            )}
          </ul>
        </section>
        <section>
          <SectionTitle>Edges</SectionTitle>
          <ul className="max-h-[360px] space-y-1.5 overflow-auto rounded-xl ring-1 ring-foreground/10 p-3 text-[12px]">
            {graph.edges.length === 0 ? (
              <li className="text-muted-foreground">No edges for this ref.</li>
            ) : (
              graph.edges.map((e, i) => {
                const ends = edgeEnds(e);
                return (
                  <li key={`${ends.from}-${ends.to}-${i}`} className="font-mono text-[11px]">
                    {ends.from}{" "}
                    <span className="text-muted-foreground">—{ends.relation}→</span> {ends.to}
                  </li>
                );
              })
            )}
          </ul>
        </section>
      </div>

      {graph.events.length ? (
        <section>
          <SectionTitle>Recent lineage events</SectionTitle>
          <ul className="space-y-1 rounded-xl bg-muted/30 p-3 text-[12px] ring-1 ring-foreground/10">
            {graph.events.slice(-12).map((ev, i) => (
              <li key={`${ev.job}-${i}`}>
                <span className="font-medium">{ev.action}</span>
                <span className="text-muted-foreground"> · {ev.job}</span>
                {ev.ts ? <span className="text-muted-foreground"> · {ev.ts}</span> : null}
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}
