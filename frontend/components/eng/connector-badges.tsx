"use client";

import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { API_PROXY_PREFIX } from "@/lib/api";

export type ConnectorBadgeDto = {
  connector_id: string;
  label: string;
  health: string;
  last_sync_at: string | null;
  simulated: boolean;
  category: string;
  records_synced: number;
};

function healthVariant(health: string): "default" | "secondary" | "destructive" | "outline" {
  if (health === "healthy") return "default";
  if (health === "degraded" || health === "never_synced") return "secondary";
  if (health === "offline") return "destructive";
  return "outline";
}

/** Embeddable strip for governance / catalog / lineage pages (WS-B/C/D). */
export function ConnectorBadges({ compact = false }: { compact?: boolean }) {
  const [badges, setBadges] = useState<ConnectorBadgeDto[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_PROXY_PREFIX}/v1/connectors/badges`, { cache: "no-store" })
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return (await res.json()) as ConnectorBadgeDto[];
      })
      .then(setBadges)
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "failed"));
  }, []);

  if (error) {
    return (
      <p className="text-xs text-muted-foreground">Connector badges unavailable ({error}).</p>
    );
  }

  if (!badges.length) {
    return <p className="text-xs text-muted-foreground">Loading connector badges…</p>;
  }

  return (
    <div className={compact ? "flex flex-wrap gap-1.5" : "flex flex-wrap gap-2"}>
      {badges.map((b) => (
        <Badge key={b.connector_id} variant={healthVariant(b.health)} title={b.last_sync_at ?? "never synced"}>
          {b.simulated ? "SIM · " : ""}
          {b.label}
          <span className="opacity-70">· {b.health}</span>
        </Badge>
      ))}
    </div>
  );
}
