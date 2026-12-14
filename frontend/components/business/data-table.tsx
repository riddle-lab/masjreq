"use client";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { StatusPill } from "./status-pill";

function cellValue(value: unknown): string {
  if (value === null || value === undefined) return "—";
  if (typeof value === "boolean") return value ? "yes" : "no";
  return String(value);
}

function looksLikeStatus(key: string): boolean {
  return key === "status" || key === "decision" || key === "severity" || key === "action";
}

export function BiDataTable({
  rows,
  caption,
  maxRows = 12,
}: {
  rows: Record<string, unknown>[];
  caption?: string;
  maxRows?: number;
}) {
  if (!rows.length) {
    return <p className="text-xs text-muted-foreground">No rows.</p>;
  }
  const columns = Object.keys(rows[0] ?? {});
  const shown = rows.slice(0, maxRows);

  return (
    <div className="space-y-2">
      {caption ? <div className="text-[11px] font-medium text-muted-foreground">{caption}</div> : null}
      <div className="overflow-hidden rounded-xl border border-border/70 bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              {columns.map((c) => (
                <TableHead key={c} className="whitespace-nowrap text-[11px] capitalize">
                  {c.replaceAll("_", " ")}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {shown.map((row, idx) => (
              <TableRow key={idx}>
                {columns.map((c) => {
                  const raw = row[c];
                  const text = cellValue(raw);
                  return (
                    <TableCell key={c} className="max-w-[220px] truncate text-xs tabular-nums">
                      {looksLikeStatus(c) ? <StatusPill status={text} /> : text}
                    </TableCell>
                  );
                })}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      {rows.length > maxRows ? (
        <p className="text-[10px] text-muted-foreground">
          Showing {maxRows} of {rows.length} rows
        </p>
      ) : null}
    </div>
  );
}
