import {
  Activity,
  Bot,
  Brain,
  Database,
  Gauge,
  GitBranch,
  Layers,
  Plug,
  ScrollText,
  Shield,
  Workflow,
  type LucideIcon,
} from "lucide-react";

export type EngNavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
  hint?: string;
};

export const ENG_NAV: EngNavItem[] = [
  { href: "/e/overview", label: "Overview", icon: Gauge },
  { href: "/e/pipelines", label: "Pipelines", icon: Workflow, hint: "Pipeline design" },
  { href: "/e/medallion", label: "Medallion", icon: Layers, hint: "Bronze · Silver · Gold" },
  { href: "/e/governance", label: "Governance", icon: Shield, hint: "DQ & policies" },
  { href: "/e/catalog", label: "Catalog", icon: Database, hint: "Data products" },
  { href: "/e/knowledge", label: "Knowledge", icon: ScrollText, hint: "Knowledge products" },
  { href: "/e/contexts", label: "Contexts", icon: GitBranch, hint: "Context engineering" },
  { href: "/e/connectors", label: "Connectors", icon: Plug, hint: "Enterprise connectors" },
  { href: "/e/agents", label: "Agents", icon: Bot, hint: "Portable agents" },
  { href: "/e/ai", label: "Private AI", icon: Brain, hint: "LLM / ML" },
  { href: "/e/lineage", label: "Lineage", icon: Activity },
];

export function isEngActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}
