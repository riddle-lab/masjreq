import Link from "next/link";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <main className="mx-auto w-full max-w-3xl space-y-6 p-6">
      <PageHeader
        title="Page not found"
        description="This route is not part of the Data360 console."
      />
      <div className="rounded-lg border border-dashed border-zinc-300 p-6 text-sm text-zinc-600 dark:border-zinc-700 dark:text-zinc-300">
        <p className="font-medium text-zinc-900 dark:text-zinc-100">404</p>
        <p className="mt-2">The page you asked for is not in the Business or Engineering shell.</p>
        <Button variant="outline" size="sm" className="mt-4" render={<Link href="/home" />}>
          Back to home
        </Button>
      </div>
    </main>
  );
}
