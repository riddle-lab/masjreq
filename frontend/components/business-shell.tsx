"use client";

import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { BUSINESS_NAV } from "@/lib/business-nav";

export function BusinessShell({ children }: { children: ReactNode }) {
  return (
    <AppShell
      title="Business"
      sideLabel="Business persona"
      nav={BUSINESS_NAV}
      switchHref="/e/overview"
      switchLabel="Switch to Engineering →"
    >
      {children}
    </AppShell>
  );
}
