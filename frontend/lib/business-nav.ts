import {
  BarChart3,
  Bot,
  CreditCard,
  Home,
  LineChart,
  Scale,
  Settings,
  Wallet,
  type LucideIcon,
} from "lucide-react";

export type BusinessNavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
  hint?: string;
};

export const BUSINESS_NAV: BusinessNavItem[] = [
  { href: "/b/today", label: "Today", icon: Home, hint: "All use-case KPIs" },
  {
    href: "/b/counterparty-limits",
    label: "Limits",
    icon: Scale,
    hint: "Counterparty limit headroom",
  },
  { href: "/b/credit", label: "Credit", icon: CreditCard, hint: "Credit decisions" },
  { href: "/b/funding", label: "Funding", icon: Wallet, hint: "Funding & liquidity" },
  { href: "/b/fx-pnl", label: "FX PnL", icon: LineChart, hint: "FX daily PnL" },
  { href: "/b/ask", label: "Context chat", icon: Bot, hint: "Ask with evidence" },
  { href: "/b/reports", label: "Reports", icon: BarChart3, hint: "Saved views" },
  { href: "/b/settings", label: "Settings", icon: Settings, hint: "Preferences" },
];

export function isBusinessActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}
