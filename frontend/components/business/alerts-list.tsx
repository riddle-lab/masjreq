import Link from "next/link";
import { Bell } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusPill } from "./status-pill";
import type { AlertItem } from "./types";

export function AlertsList({ alerts, title = "Alerts" }: { alerts: AlertItem[]; title?: string }) {
  return (
    <Card size="sm">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-sm">
          <Bell className="size-4" />
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {alerts.length === 0 ? (
          <p className="text-xs text-muted-foreground">No open alerts.</p>
        ) : (
          alerts.map((a) => {
            const inner = (
              <div className="rounded-lg border border-border/60 bg-background/50 px-3 py-2 transition-colors hover:bg-muted/40">
                <div className="flex items-center gap-2">
                  <StatusPill status={a.severity} />
                  <span className="text-xs font-medium">{a.title}</span>
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-muted-foreground">{a.detail}</p>
              </div>
            );
            return a.href ? (
              <Link key={a.id} href={a.href} className="block">
                {inner}
              </Link>
            ) : (
              <div key={a.id}>{inner}</div>
            );
          })
        )}
      </CardContent>
    </Card>
  );
}
