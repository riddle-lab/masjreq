import { BUSINESS_PERSONA_IDS, isBusinessPersonaId } from "@/lib/personas";

export const SESSION_COOKIE = "d360_session";

export const DEV_AUTH_SECRET = "data360-dev-secret-change-me";

export function authSecret(): string {
  return process.env.AUTH_SECRET || process.env.DATA360_AUTH_SECRET || DEV_AUTH_SECRET;
}

export function serverApiBase(): string {
  return (
    process.env.DATA360_API_BASE ||
    process.env.NEXT_PUBLIC_API_BASE ||
    "http://localhost:8000"
  ).replace(/\/$/, "");
}

export type SessionClaims = {
  sub: string;
  sid: string;
  persona: string;
  onb: number;
};

export const BUSINESS_PERSONAS: ReadonlySet<string> = BUSINESS_PERSONA_IDS;

export function isBusinessPersona(persona: string | undefined | null): boolean {
  return isBusinessPersonaId(persona);
}

export const BUSINESS_HOME = "/b/today";
export const ENGINEERING_HOME = "/e/overview";
export const BUSINESS_WELCOME = "/b/today";
