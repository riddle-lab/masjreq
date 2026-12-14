"use client";

import { useState } from "react";
import { Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { AskAboutThis } from "./ask-about-this";
import { StatusPill } from "./status-pill";

type DecisionCardProps = {
  title: string;
  question: string;
  decision: string;
  summary: string;
  kpIds?: string[];
  dpIds?: string[];
  metrics?: { label: string; value: string }[];
  extra?: React.ReactNode;
  useCaseId?: string;
  contextId?: string;
  drawerTitle?: string;
};

export function DecisionCard(props: DecisionCardProps) {
  const [open, setOpen] = useState(false);
  const {
    title,
    question,
    decision,
    summary,
    kpIds = [],
    dpIds = [],
    metrics = [],
    extra,
    useCaseId,
    contextId,
    drawerTitle = "Explain decision",
  } = props;

  return (
    <>
      <Card className="border-[color-mix(in_oklch,var(--chart-1),transparent_70%)] bg-[color-mix(in_oklch,var(--chart-1),transparent_94%)]">
        <CardHeader className="pb-2">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Sparkles className="size-4 text-[var(--chart-1)]" />
                {title}
              </CardTitle>
              <CardDescription className="mt-1 max-w-[60ch]">{question}</CardDescription>
            </div>
            <StatusPill status={decision} />
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-sm leading-relaxed">{summary}</p>
          {metrics.length > 0 ? (
            <div className="grid grid-cols-2 gap-2 md:grid-cols-3">
              {metrics.map((m) => (
                <div key={m.label} className="rounded-lg bg-background/70 px-2.5 py-2">
                  <div className="text-[10px] text-muted-foreground">{m.label}</div>
                  <div className="text-xs font-medium tabular-nums">{m.value}</div>
                </div>
              ))}
            </div>
          ) : null}
          {extra}
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" onClick={() => setOpen(true)}>
              Explain
            </Button>
            <AskAboutThis prompt={question} useCaseId={useCaseId} contextId={contextId} />
          </div>
        </CardContent>
      </Card>

      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent className="w-full sm:max-w-md">
          <SheetHeader>
            <SheetTitle>{drawerTitle}</SheetTitle>
            <SheetDescription>{question}</SheetDescription>
          </SheetHeader>
          <div className="mt-4 space-y-4 px-1">
            <div className="flex items-center gap-2">
              <span className="text-xs text-muted-foreground">Decision</span>
              <StatusPill status={decision} />
            </div>
            <p className="text-sm leading-relaxed">{summary}</p>
            {metrics.length > 0 ? (
              <div className="space-y-2">
                <div className="text-[11px] font-medium text-muted-foreground">Evidence metrics</div>
                {metrics.map((m) => (
                  <div key={m.label} className="flex justify-between gap-3 text-xs">
                    <span className="text-muted-foreground">{m.label}</span>
                    <span className="font-medium tabular-nums">{m.value}</span>
                  </div>
                ))}
              </div>
            ) : null}
            {kpIds.length > 0 ? (
              <div>
                <div className="text-[11px] font-medium text-muted-foreground">Knowledge products</div>
                <ul className="mt-1 space-y-1 font-mono text-[11px]">
                  {kpIds.map((id) => (
                    <li key={id}>{id}</li>
                  ))}
                </ul>
              </div>
            ) : null}
            {dpIds.length > 0 ? (
              <div>
                <div className="text-[11px] font-medium text-muted-foreground">Data products</div>
                <ul className="mt-1 space-y-1 font-mono text-[11px]">
                  {dpIds.map((id) => (
                    <li key={id}>{id}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </div>
        </SheetContent>
      </Sheet>
    </>
  );
}
