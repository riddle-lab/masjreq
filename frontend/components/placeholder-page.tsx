import { PageHeader } from "@/components/page-header";

export function PlaceholderPage({
  title,
  description,
  workstream,
}: {
  title: string;
  description: string;
  workstream: string;
}) {
  return (
    <div className="space-y-4">
      <PageHeader title={title} description={description} />
      <div className="rounded-lg border border-dashed border-zinc-300 bg-white p-6 text-sm text-zinc-600 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300">
        <p className="font-medium text-zinc-900 dark:text-zinc-100">Foundation placeholder</p>
        <p className="mt-2">
          Owned by workstream <code className="rounded bg-zinc-100 px-1 dark:bg-zinc-800">{workstream}</code>.
          API routers are registered; feature implementation lands in parallel streams.
        </p>
      </div>
    </div>
  );
}
