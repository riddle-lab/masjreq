import Link from "next/link";
import { Badge } from "@/components/ui/badge";

export type ProblemResultItem = {
  useCaseId: string;
  title: string;
  problem: string;
  result: string;
  href?: string;
  askHref?: string;
  tags?: string[];
};

const DEFAULT_STRIPS: ProblemResultItem[] = [
  {
    useCaseId: "UC-CPTY-LIMIT",
    title: "Counterparty limits",
    problem:
      "Bank X appears as CUST_8821 (Flexcube), BX_DXB (MT5) and BNKX (FMC) with a duplicate FX swap booking.",
    result: "Golden CPTY-BANKX-001 · util 82.3% · headroom AED 8.83m · decision refer",
    href: "/b/counterparty-limits",
    askHref: "/b/ask",
    tags: ["DEF-ID-MISMATCH-BANKX", "DEF-DUP-FXSWAP-BANKX"],
  },
  {
    useCaseId: "UC-CREDIT-DECISION",
    title: "Credit decisions",
    problem: "CUST-RET-5501 personal loan application is missing employment evidence.",
    result: "APP-5500 · decision refer (missing employment) · policy KP applied",
    href: "/b/credit",
    tags: ["CUST-RET-5501"],
  },
  {
    useCaseId: "UC-FUNDING-LIQUIDITY",
    title: "Funding & liquidity",
    problem: "AED nostro disagrees with Flexcube GL cash by ~AED 1.25m (recon break).",
    result: "LCR 1.2195 · place overnight · break flagged, not blocking",
    href: "/b/funding",
    tags: ["DEF-NOSTRO-GL-MISMATCH"],
  },
  {
    useCaseId: "UC-FX-DAILY-PNL",
    title: "FX daily PnL",
    problem: "Parallel FMC and TradeNet bookings double-count the same economic FX spot.",
    result: "Daily PnL −AED 1.20m · suspects FMC-FXS-PNL-DUP / TN-FXS-PNL-DUP",
    href: "/b/fx-pnl",
    tags: ["DEF-DOUBLE-COUNT-PNL"],
  },
];

export function ProblemResultStrip({
  items = DEFAULT_STRIPS,
  compact = false,
}: {
  items?: ProblemResultItem[];
  compact?: boolean;
}) {
  return (
    <div className={compact ? "space-y-2" : "space-y-3"}>
      <div className="flex items-end justify-between gap-3">
        <div>
          <p className="text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
            Source problem → governed result
          </p>
          <p className="mt-1 text-[12.5px] text-muted-foreground">
            Each tile closes a defect from the raw treasury landscape using gold data products and
            published contexts.
          </p>
        </div>
        <Link
          href="/e/overview"
          className="text-[11px] text-muted-foreground underline-offset-2 hover:underline"
        >
          Engineering journey
        </Link>
      </div>
      <div className={`grid gap-2 ${compact ? "" : "md:grid-cols-2"}`}>
        {items.map((item) => (
          <div
            key={item.useCaseId}
            className="rounded-xl border border-foreground/10 bg-card p-3 text-[12px]"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium">{item.title}</span>
              <Badge variant="outline">{item.useCaseId}</Badge>
            </div>
            <p className="mt-2 text-muted-foreground">
              <span className="font-medium text-foreground">Problem · </span>
              {item.problem}
            </p>
            <p className="mt-1">
              <span className="font-medium">Result · </span>
              {item.result}
            </p>
            {item.tags?.length ? (
              <p className="mt-1.5 font-mono text-[10px] text-muted-foreground">
                {item.tags.join(" · ")}
              </p>
            ) : null}
            <div className="mt-2 flex flex-wrap gap-3 text-[11px]">
              {item.href ? (
                <Link href={item.href} className="underline-offset-2 hover:underline">
                  Open BI
                </Link>
              ) : null}
              {item.askHref ? (
                <Link href={item.askHref} className="underline-offset-2 hover:underline">
                  Ask context
                </Link>
              ) : null}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function problemStripForUseCase(useCaseId: string): ProblemResultItem | undefined {
  return DEFAULT_STRIPS.find((s) => s.useCaseId === useCaseId);
}
