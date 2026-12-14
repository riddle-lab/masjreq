import type { ReactNode } from "react";
import { EngineeringShell } from "@/components/eng-shell";

export default function EngineeringLayout({ children }: { children: ReactNode }) {
  return <EngineeringShell>{children}</EngineeringShell>;
}
