"use client";

import { useMemo, useState } from "react";
import { useApiData } from "@/lib/use-api";
import { PageHeader, SectionTitle } from "@/components/page-header";
import { Badge } from "@/components/ui/badge";

type Attribute = {
  name: string;
  business_term: string;
  data_type: string;
  nullable: boolean;
  description: string;
};

type DataProduct = {
  id: string;
  name: string;
  domain: string;
  layer: string;
  description: string;
  owner: string;
  certification: string;
  attributes: Attribute[];
  use_cases: string[];
  version: string;
  sla?: { freshness?: string; availability?: string };
  freshness?: string;
  quality_score?: number;
  table?: string;
};

type ProductDetail = DataProduct & {
  preview?: Record<string, unknown>[];
  lineage?: {
    nodes: { id: string; kind: string; layer?: string }[];
    edges: { from: string; to: string; job?: string }[];
  };
};

export function CatalogExplorer() {
  const products = useApiData<DataProduct[]>("/api/v1/lakehouse/data-products");
  const [selected, setSelected] = useState<string | null>(null);
  const detailPath = useMemo(
    () => (selected ? `/api/v1/lakehouse/data-products/${selected}` : null),
    [selected],
  );
  const detail = useApiData<ProductDetail>(detailPath);

  const mermaid = useMemo(() => {
    const lin = detail.data?.lineage;
    if (!lin?.nodes?.length) return "";
    const lines = ["flowchart TB"];
    for (const node of lin.nodes.slice(0, 40)) {
      const safe = node.id.replace(/[^a-zA-Z0-9]/g, "_");
      lines.push(`  ${safe}["${node.id}"]`);
    }
    for (const edge of (lin.edges || []).slice(0, 60)) {
      const a = edge.from.replace(/[^a-zA-Z0-9]/g, "_");
      const b = edge.to.replace(/[^a-zA-Z0-9]/g, "_");
      lines.push(`  ${a} --> ${b}`);
    }
    return lines.join("\n");
  }, [detail.data]);

  return (
    <div>
      <PageHeader
        title="Data product catalog"
        description="Certified Gold data products with contracts, SLAs, quality, and lineage."
      />

      <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <section>
          <SectionTitle>Registry</SectionTitle>
          <div className="max-h-[560px] space-y-2 overflow-auto pr-1">
            {(products.data || []).map((dp) => (
              <button
                key={dp.id}
                type="button"
                onClick={() => setSelected(dp.id)}
                className={`w-full rounded-xl p-3 text-left ring-1 transition ${
                  selected === dp.id
                    ? "bg-foreground text-background ring-foreground"
                    : "bg-card ring-foreground/10 hover:bg-muted/40"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-[11px] opacity-80">{dp.id}</span>
                  <Badge variant={selected === dp.id ? "secondary" : "outline"}>
                    {dp.certification}
                  </Badge>
                </div>
                <div className="mt-1 text-[14px] font-medium">{dp.name}</div>
                <div className="mt-1 text-[11px] opacity-70">
                  {dp.domain} · v{dp.version} · {dp.owner}
                </div>
              </button>
            ))}
          </div>
        </section>

        <section>
          {!selected || !detail.data ? (
            <p className="text-[12px] text-muted-foreground">
              Select a data product to view attributes, SLA, and lineage.
            </p>
          ) : (
            <>
              <SectionTitle>{detail.data.name}</SectionTitle>
              <p className="mb-3 max-w-[62ch] text-[13px] text-muted-foreground">
                {detail.data.description}
              </p>
              <div className="mb-4 flex flex-wrap gap-2">
                <Badge variant="secondary">quality {detail.data.quality_score ?? "—"}</Badge>
                <Badge variant="outline">freshness {detail.data.freshness || "—"}</Badge>
                <Badge variant="outline">
                  SLA {detail.data.sla?.freshness || "T+0 EOD"}
                </Badge>
                {(detail.data.use_cases || []).map((uc) => (
                  <Badge key={uc} variant="outline">
                    {uc}
                  </Badge>
                ))}
              </div>

              <SectionTitle>Attributes</SectionTitle>
              <div className="mb-6 overflow-auto rounded-xl ring-1 ring-foreground/10">
                <table className="w-full text-left text-[12px]">
                  <thead className="bg-muted/50 text-muted-foreground">
                    <tr>
                      <th className="px-3 py-2 font-medium">Name</th>
                      <th className="px-3 py-2 font-medium">Business term</th>
                      <th className="px-3 py-2 font-medium">Type</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(detail.data.attributes || []).map((attr) => (
                      <tr key={attr.name} className="border-t border-foreground/5">
                        <td className="px-3 py-2 font-mono text-[11px]">{attr.name}</td>
                        <td className="px-3 py-2">{attr.business_term || attr.description}</td>
                        <td className="px-3 py-2 text-muted-foreground">{attr.data_type}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <SectionTitle>Lineage graph</SectionTitle>
              <pre className="mb-6 overflow-x-auto whitespace-pre-wrap rounded-xl bg-muted/40 p-3 font-mono text-[11px] text-muted-foreground ring-1 ring-foreground/10">
                {mermaid || "Run the pipeline to populate lineage events."}
              </pre>

              {(detail.data.preview || []).length > 0 ? (
                <>
                  <SectionTitle>Sample rows</SectionTitle>
                  <div className="overflow-auto rounded-xl ring-1 ring-foreground/10">
                    <table className="w-full min-w-[520px] text-left text-[11px]">
                      <thead className="bg-muted/50 text-muted-foreground">
                        <tr>
                          {Object.keys(detail.data.preview![0])
                            .slice(0, 6)
                            .map((col) => (
                              <th key={col} className="px-2 py-2 font-medium">
                                {col}
                              </th>
                            ))}
                        </tr>
                      </thead>
                      <tbody>
                        {detail.data.preview!.slice(0, 8).map((row, idx) => (
                          <tr key={idx} className="border-t border-foreground/5">
                            {Object.keys(detail.data!.preview![0])
                              .slice(0, 6)
                              .map((col) => (
                                <td key={col} className="max-w-[140px] truncate px-2 py-1.5">
                                  {String(row[col] ?? "")}
                                </td>
                              ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </>
              ) : null}
            </>
          )}
        </section>
      </div>
    </div>
  );
}
