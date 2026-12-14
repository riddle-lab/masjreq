export type ExperienceSide = "business" | "engineering";

export type PersonaCatalogEntry = {
  persona: string;
  label: string;
  displayName: string;
  side: ExperienceSide;
  landing: string;
  landingLabel: string;
  highlights: string[];
};

export const PERSONA_CATALOG: readonly PersonaCatalogEntry[] = [
  {
    persona: "treasury_manager",
    label: "Treasury Manager",
    displayName: "Layla Al-Hassan",
    side: "business",
    landing: "/b/today",
    landingLabel: "Today",
    highlights: ["Treasury KPIs", "Limit headroom", "Context chat"],
  },
  {
    persona: "risk_manager",
    label: "Risk Manager",
    displayName: "Omar Farouk",
    side: "business",
    landing: "/b/counterparty-limits",
    landingLabel: "Limits",
    highlights: ["Counterparty exposure", "Credit decisions", "Evidence trail"],
  },
  {
    persona: "data_engineer",
    label: "Data Engineer",
    displayName: "Priya Nair",
    side: "engineering",
    landing: "/e/overview",
    landingLabel: "Overview",
    highlights: ["Medallion pipelines", "Data products", "Connectors"],
  },
  {
    persona: "governance_lead",
    label: "Governance Lead",
    displayName: "James Okonkwo",
    side: "engineering",
    landing: "/e/governance",
    landingLabel: "Governance",
    highlights: ["DQ & catalog", "KP review", "Context publish"],
  },
] as const;

export const BUSINESS_PERSONA_IDS: ReadonlySet<string> = new Set(
  PERSONA_CATALOG.filter((p) => p.side === "business").map((p) => p.persona),
);

export const ENGINEERING_PERSONA_IDS: ReadonlySet<string> = new Set(
  PERSONA_CATALOG.filter((p) => p.side === "engineering").map((p) => p.persona),
);

export function personaEntry(persona: string | undefined | null): PersonaCatalogEntry | undefined {
  if (!persona) return undefined;
  return PERSONA_CATALOG.find((p) => p.persona === persona);
}

export function personasForSide(side: ExperienceSide): PersonaCatalogEntry[] {
  return PERSONA_CATALOG.filter((p) => p.side === side);
}

export function isBusinessPersonaId(persona: string | undefined | null): boolean {
  return !!persona && BUSINESS_PERSONA_IDS.has(persona);
}

export function isEngineeringPersonaId(persona: string | undefined | null): boolean {
  return !!persona && ENGINEERING_PERSONA_IDS.has(persona);
}

export function initials(displayName: string): string {
  const parts = displayName.replace(/\(.*?\)/g, "").trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "?";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}
