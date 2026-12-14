import { cn } from "@/lib/utils";
import { statusTone } from "./format";

const toneClass = {
  good: "bg-[color-mix(in_oklch,var(--status-good),transparent_88%)] text-[var(--status-good)] ring-[color-mix(in_oklch,var(--status-good),transparent_70%)]",
  watch:
    "bg-[color-mix(in_oklch,var(--status-watch),transparent_88%)] text-[var(--status-watch)] ring-[color-mix(in_oklch,var(--status-watch),transparent_70%)]",
  bad: "bg-[color-mix(in_oklch,var(--status-bad),transparent_88%)] text-[var(--status-bad)] ring-[color-mix(in_oklch,var(--status-bad),transparent_70%)]",
  neutral: "bg-muted text-muted-foreground ring-border",
} as const;

export function StatusPill({
  status,
  label,
  className,
}: {
  status: string;
  label?: string;
  className?: string;
}) {
  const tone = statusTone(status);
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium capitalize ring-1 ring-inset",
        toneClass[tone],
        className,
      )}
    >
      {label ?? status.replaceAll("_", " ")}
    </span>
  );
}
