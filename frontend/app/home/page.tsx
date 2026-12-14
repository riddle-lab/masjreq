import Link from "next/link";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center gap-6 px-6">
      <p className="text-sm uppercase tracking-[0.2em] text-zinc-500">Virtusa · Mashreq RFP</p>
      <h1 className="text-4xl font-semibold tracking-tight">Data360</h1>
      <p className="max-w-xl text-lg text-zinc-600 dark:text-zinc-300">
        Treasury data platform and Context Layer demo — data products, knowledge products,
        and governed decisions for counterparty limits, credit, funding, and FX PnL.
      </p>
      <div className="flex gap-3">
        <Link
          href="/login"
          className="rounded-md bg-zinc-900 px-4 py-2 text-sm text-white dark:bg-zinc-100 dark:text-zinc-900"
        >
          Enter demo
        </Link>
        <Link href="/b/today" className="rounded-md border px-4 py-2 text-sm">
          Business
        </Link>
        <Link href="/e/overview" className="rounded-md border px-4 py-2 text-sm">
          Engineering
        </Link>
      </div>
    </main>
  );
}
