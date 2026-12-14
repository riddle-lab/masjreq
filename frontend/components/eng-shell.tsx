"use client";

import type { ReactNode } from "react";
import { AppShell } from "@/components/app-shell";
import { ENG_NAV } from "@/lib/eng-nav";

export function EngineeringShell({ children }: { children: ReactNode }) {
  return (
    <AppShell
      title="Engineering"
      sideLabel="Data Engineering persona"
      nav={ENG_NAV}
      switchHref="/b/today"
      switchLabel="← Switch to Business"
    >
      {children}
    </AppShell>
  );
}
