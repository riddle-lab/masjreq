import { Skeleton } from "@/components/ui/skeleton";

export function BiLoading() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-10 w-72" />
      <Skeleton className="h-4 w-full max-w-xl" />
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        <Skeleton className="h-36" />
        <Skeleton className="h-36" />
        <Skeleton className="h-36" />
        <Skeleton className="h-36" />
      </div>
      <Skeleton className="h-56 w-full" />
    </div>
  );
}

export function BiError({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-dashed border-[color-mix(in_oklch,var(--status-bad),transparent_50%)] bg-card p-6 text-sm">
      <p className="font-medium">Could not load BI data</p>
      <p className="mt-1 text-muted-foreground">{message}</p>
      <p className="mt-3 text-xs text-muted-foreground">
        Start the API with <code className="rounded bg-muted px-1">make demo-api</code> then refresh.
      </p>
    </div>
  );
}
