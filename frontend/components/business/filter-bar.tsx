"use client";

import { useMemo, useState } from "react";
import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import type { FilterOptions } from "./types";

export type BiFilters = {
  date: string;
  desk: string;
  currency: string;
  counterparty: string;
};

export function FilterBar({
  options,
  onChange,
  onExport,
  exportLabel = "Export",
}: {
  options: FilterOptions;
  onChange?: (filters: BiFilters) => void;
  onExport?: () => void;
  exportLabel?: string;
}) {
  const defaults = useMemo<BiFilters>(
    () => ({
      date: options.dates[0] ?? "2026-12-14",
      desk: "All desks",
      currency: "All CCY",
      counterparty: "All counterparties",
    }),
    [options.dates],
  );
  const [filters, setFilters] = useState<BiFilters>(defaults);

  const update = (patch: Partial<BiFilters>) => {
    const next = { ...filters, ...patch };
    setFilters(next);
    onChange?.(next);
  };

  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-border/70 bg-card/70 p-2.5">
      <Select value={filters.date} onValueChange={(v) => update({ date: v ?? filters.date })}>
        <SelectTrigger size="sm" className="min-w-[120px]">
          <SelectValue placeholder="Date" />
        </SelectTrigger>
        <SelectContent>
          {options.dates.map((d) => (
            <SelectItem key={d} value={d}>
              {d}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select value={filters.desk} onValueChange={(v) => update({ desk: v ?? filters.desk })}>
        <SelectTrigger size="sm" className="min-w-[130px]">
          <SelectValue placeholder="Desk" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="All desks">All desks</SelectItem>
          {options.desks.map((d) => (
            <SelectItem key={d} value={d}>
              {d}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select
        value={filters.currency}
        onValueChange={(v) => update({ currency: v ?? filters.currency })}
      >
        <SelectTrigger size="sm" className="min-w-[110px]">
          <SelectValue placeholder="Currency" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="All CCY">All CCY</SelectItem>
          {options.currencies.map((c) => (
            <SelectItem key={c} value={c}>
              {c}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <Select
        value={filters.counterparty}
        onValueChange={(v) => update({ counterparty: v ?? filters.counterparty })}
      >
        <SelectTrigger size="sm" className="min-w-[180px]">
          <SelectValue placeholder="Counterparty" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="All counterparties">All counterparties</SelectItem>
          {options.counterparties.map((c) => (
            <SelectItem key={c} value={c}>
              {c}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      <div className="ml-auto">
        <Button variant="outline" size="sm" onClick={onExport} type="button">
          <Download className="size-3.5" />
          {exportLabel}
        </Button>
      </div>
    </div>
  );
}
