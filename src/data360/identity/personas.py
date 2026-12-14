"""Demo personas for Business and Engineering sides."""

from pydantic import BaseModel


class DemoPersona(BaseModel):
    id: str
    label: str
    display_name: str
    side: str  # business | engineering
    landing: str


DEMO_PERSONAS: list[DemoPersona] = [
    DemoPersona(
        id="treasury_manager",
        label="Treasury Manager",
        display_name="Layla Al-Hassan",
        side="business",
        landing="/b/today",
    ),
    DemoPersona(
        id="risk_manager",
        label="Risk Manager",
        display_name="Omar Farouk",
        side="business",
        landing="/b/counterparty-limits",
    ),
    DemoPersona(
        id="data_engineer",
        label="Data Engineer",
        display_name="Priya Nair",
        side="engineering",
        landing="/e/overview",
    ),
    DemoPersona(
        id="governance_lead",
        label="Governance Lead",
        display_name="James Okonkwo",
        side="engineering",
        landing="/e/governance",
    ),
]


def get_persona(persona_id: str) -> DemoPersona | None:
    return next((p for p in DEMO_PERSONAS if p.id == persona_id), None)
