#!/usr/bin/env python3
"""Build the Mashreq Data360 business deck (python-pptx).

Usage (from repo root):

    uv run python docs/demo/build_business_deck.py

Optional:

    DATA360_SCREENSHOT_DIR=/path/to/demo-screenshots \\
      uv run python docs/demo/build_business_deck.py

Writes: docs/demo/Data360_Mashreq_Business_Deck.pptx
"""

from __future__ import annotations

import os
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# Widescreen 16:9
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Executive palette (navy / teal / warm sand — avoid purple-on-white defaults)
NAVY = RGBColor(0x0B, 0x1F, 0x33)
NAVY_MID = RGBColor(0x14, 0x32, 0x4A)
TEAL = RGBColor(0x1F, 0x8A, 0x70)
TEAL_SOFT = RGBColor(0x2A, 0xA8, 0x8A)
SAND = RGBColor(0xF4, 0xEF, 0xE6)
IVORY = RGBColor(0xFB, 0xF9, 0xF5)
INK = RGBColor(0x1A, 0x1F, 0x26)
MUTED = RGBColor(0x5A, 0x64, 0x72)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
AMBER = RGBColor(0xC4, 0x7E, 0x1A)
CARD = RGBColor(0xEE, 0xF3, 0xF7)

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_PPTX = Path(__file__).resolve().parent / "Data360_Mashreq_Business_Deck.pptx"

DEFAULT_SHOT_DIRS = [
    Path(os.environ["DATA360_SCREENSHOT_DIR"])
    if os.environ.get("DATA360_SCREENSHOT_DIR")
    else None,
    Path("/cursor/stores/bc-e196f97e-df88-42d9-bae8-5506fc91c15b/media/demo-screenshots"),
    Path("/cursor/stores/self/media/demo-screenshots"),
    REPO_ROOT / "docs" / "demo" / "screenshots",
]


def find_shots() -> Path:
    for candidate in DEFAULT_SHOT_DIRS:
        if candidate and candidate.is_dir():
            return candidate
    raise SystemExit(
        "Screenshot directory not found. Set DATA360_SCREENSHOT_DIR or place PNGs under "
        "docs/demo/screenshots/."
    )


def add_textbox(
    slide,
    left,
    top,
    width,
    height,
    text: str,
    *,
    size: int = 14,
    bold: bool = False,
    color: RGBColor = INK,
    align=PP_ALIGN.LEFT,
    font_name: str = "Calibri",
) -> None:
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font_name


def add_paragraphs(
    slide,
    left,
    top,
    width,
    height,
    lines: list[str],
    *,
    size: int = 13,
    color: RGBColor = INK,
    bold_first: bool = False,
    bullet: bool = False,
) -> None:
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(6)
        if bullet:
            # Manual bullet — reliable across renderers
            text = f"•  {line}" if not line.startswith("•") else line
        else:
            text = line
        run = p.add_run()
        run.text = text
        run.font.size = Pt(size)
        run.font.bold = bold_first and i == 0
        run.font.color.rgb = color
        run.font.name = "Calibri"


def fill_shape(shape, color: RGBColor) -> None:
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()


def add_rect(slide, left, top, width, height, color: RGBColor):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    fill_shape(shape, color)
    return shape


def add_round_rect(slide, left, top, width, height, color: RGBColor):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    fill_shape(shape, color)
    # Soften corners slightly
    try:
        shape.adjustments[0] = 0.08
    except Exception:
        pass
    return shape


def footer(slide, page: int, total: int = 9, *, color: RGBColor = MUTED) -> None:
    add_textbox(
        slide,
        Inches(0.5),
        Inches(7.1),
        Inches(10),
        Inches(0.3),
        "Data360 · Mashreq Treasury RFP demo · Confidential",
        size=10,
        color=color,
    )
    add_textbox(
        slide,
        Inches(11.5),
        Inches(7.1),
        Inches(1.3),
        Inches(0.3),
        f"{page} / {total}",
        size=10,
        color=color,
        align=PP_ALIGN.RIGHT,
    )


def header_bar(slide, eyebrow: str, title: str) -> None:
    add_rect(slide, 0, 0, SLIDE_W, Inches(1.15), NAVY)
    add_textbox(slide, Inches(0.55), Inches(0.18), Inches(12), Inches(0.28), eyebrow, size=11, color=TEAL_SOFT, bold=True)
    add_textbox(slide, Inches(0.55), Inches(0.45), Inches(12), Inches(0.5), title, size=26, bold=True, color=WHITE)


def picture_fit(slide, path: Path, left, top, width, height) -> None:
    if not path.exists():
        add_round_rect(slide, left, top, width, height, CARD)
        add_textbox(
            slide,
            left + Inches(0.2),
            top + height / 2 - Inches(0.2),
            width - Inches(0.4),
            Inches(0.4),
            f"Missing: {path.name}",
            size=12,
            color=MUTED,
            align=PP_ALIGN.CENTER,
        )
        return
    # Add framed background then picture
    add_round_rect(slide, left - Inches(0.04), top - Inches(0.04), width + Inches(0.08), height + Inches(0.08), NAVY_MID)
    slide.shapes.add_picture(str(path), left, top, width=width, height=height)


def new_slide(prs: Presentation):
    blank = prs.slide_layouts[6]  # blank
    return prs.slides.add_slide(blank)


def build() -> Path:
    shots = find_shots()
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    total = 9

    # --- 1 Title ---
    s = new_slide(prs)
    add_rect(s, 0, 0, SLIDE_W, SLIDE_H, NAVY)
    add_rect(s, 0, Inches(5.9), SLIDE_W, Inches(1.6), TEAL)
    add_textbox(s, Inches(0.7), Inches(1.6), Inches(11), Inches(0.4), "VIRTUSA  ·  MASHREQ BANK", size=14, color=TEAL_SOFT, bold=True)
    add_textbox(s, Inches(0.7), Inches(2.15), Inches(11.5), Inches(1.2), "Data360 + Context Layer", size=40, bold=True, color=WHITE)
    add_textbox(
        s,
        Inches(0.7),
        Inches(3.4),
        Inches(11),
        Inches(1.0),
        "Treasury decisions on governed data products and knowledge products —\n"
        "a working simulation of the Mashreq data transformation RFP.",
        size=18,
        color=SAND,
    )
    add_textbox(
        s,
        Inches(0.7),
        Inches(6.15),
        Inches(11),
        Inches(0.55),
        "Business briefing  ·  Demo as-of 14 Dec 2026  ·  Four use cases verified on live make demo",
        size=14,
        color=WHITE,
    )
    footer(s, 1, total, color=WHITE)

    # --- 2 Business problem ---
    s = new_slide(prs)
    header_bar(s, "THE CHALLENGE", "Treasury data today: fragmented and hard to trust")
    problems = [
        "Isolated sources across Flexcube, FMC, MT5, TradeNet, FinIQ, Bloomberg/ICE",
        "Customer / counterparty IDs not harmonized (Bank X appears as CUST_8821 / BX_DXB / BNKX)",
        "No single source of truth for exposure, limits, collateral, and funding",
        "Limited holistic view of realized + unrealized PnL and attribution",
        "Reporting fragmentation and duplicated bookings across parallel systems",
        "Policy knowledge stuck in documents — not bound to certified data products",
    ]
    add_paragraphs(s, Inches(0.55), Inches(1.4), Inches(6.3), Inches(4.5), problems, size=14, bullet=True)
    picture_fit(s, shots / "01-business-today.png", Inches(7.1), Inches(1.35), Inches(5.6), Inches(4.55))
    add_textbox(
        s,
        Inches(0.55),
        Inches(6.15),
        Inches(12.2),
        Inches(0.55),
        "Business outcome needed: faster pre-deal decisions, fewer limit/liquidity surprises, explainable PnL — with audit.",
        size=13,
        color=TEAL,
        bold=True,
    )
    footer(s, 2, total)

    # --- 3 Option B architecture ---
    s = new_slide(prs)
    header_bar(s, "RFP OPTION B", "Target architecture: cloud lakehouse + restricted plane")
    add_round_rect(s, Inches(0.5), Inches(1.45), Inches(6.0), Inches(4.9), CARD)
    add_textbox(s, Inches(0.75), Inches(1.65), Inches(5.5), Inches(0.4), "Azure UAE North (Dubai)", size=16, bold=True, color=NAVY)
    cloud = [
        "ADLS Gen2 · Bronze / Silver / Gold",
        "Azure Databricks Lakeflow + Delta",
        "Unity Catalog — access, lineage, audit, AI Gateway",
        "Genie / Mosaic AI agents · AI Search",
        "Shared ontology & metric views in Git",
    ]
    add_paragraphs(s, Inches(0.75), Inches(2.2), Inches(5.5), Inches(3.8), cloud, size=14, bullet=True)

    add_round_rect(s, Inches(6.85), Inches(1.45), Inches(6.0), Inches(4.9), CARD)
    add_textbox(s, Inches(7.1), Inches(1.65), Inches(5.5), Inches(0.4), "Mashreq data centre (restricted)", size=16, bold=True, color=NAVY)
    onprem = [
        "Cloudera Data Platform (NiFi, Kafka, Hive/Impala…)",
        "Oracle AI Database 26ai — vector, graph, VPD",
        "Private agent factory · ORDS MCP endpoint",
        "Data that cannot leave the bank stays here",
        "One ontology compiled to both runtimes",
    ]
    add_paragraphs(s, Inches(7.1), Inches(2.2), Inches(5.5), Inches(3.8), onprem, size=14, bullet=True)
    add_textbox(
        s,
        Inches(0.55),
        Inches(6.5),
        Inches(12.2),
        Inches(0.4),
        "This demo simulates that journey on a laptop — same business outcomes, governed contexts, portable agents.",
        size=13,
        color=MUTED,
    )
    footer(s, 3, total)

    # --- 4 Platform + Context Layer ---
    s = new_slide(prs)
    header_bar(s, "DATA360 PLATFORM", "Lakehouse + Context Layer under one hood")
    cards = [
        ("Sources", "Simulated Flexcube / FMC / MT5 / market feeds + policy docs"),
        ("Medallion", "Bronze → Silver → Gold (DuckDB / Parquet) with quarantine"),
        ("Data Products", "Certified gold DPs with contracts, DQ, SLAs"),
        ("Knowledge Products", "Policy rules extracted, reviewed, approved"),
        ("Enterprise Contexts", "Bind KPs + DPs + formulas; publish immutable versions"),
        ("Runtime", "Intent → context → rules + gold query → answer + audit"),
    ]
    for i, (title, body) in enumerate(cards):
        col = i % 3
        row = i // 3
        left = Inches(0.5 + col * 4.2)
        top = Inches(1.45 + row * 2.5)
        add_round_rect(s, left, top, Inches(4.0), Inches(2.2), CARD)
        add_rect(s, left, top, Inches(0.12), Inches(2.2), TEAL)
        add_textbox(s, left + Inches(0.35), top + Inches(0.35), Inches(3.4), Inches(0.45), title, size=16, bold=True, color=NAVY)
        add_textbox(s, left + Inches(0.35), top + Inches(0.95), Inches(3.4), Inches(0.95), body, size=13, color=MUTED)
    footer(s, 4, total)

    # --- 5 Four use cases ---
    s = new_slide(prs)
    header_bar(s, "TREASURY USE CASES", "Four contexts — business outcomes, verified numbers")
    ucs = [
        (
            "UC-1  Counterparty limits",
            "Refer new USD 10M FX swap with Bank X",
            "Util 82.3% · Headroom AED 8.83m\nFewer breaches · faster pre-deal checks",
            "02-counterparty-limits.png",
        ),
        (
            "UC-2  Credit decision",
            "Refer CUST-RET-5501 AED 250k loan",
            "Employment missing · DTI 0.38\nConsistent policy application",
            "03-credit.png",
        ),
        (
            "UC-3  Funding & liquidity",
            "Place overnight AED surplus",
            "LCR 1.2195 · Nostro AED 126.25m\nLiquidity action with ops flags",
            "04-funding.png",
        ),
        (
            "UC-4  FX daily PnL",
            "Explain -AED 1.2m desk move",
            "Realized / MTM / carry pack\nCatch double-count before GL close",
            "05-fx-pnl.png",
        ),
    ]
    for i, (title, outcome, detail, shot) in enumerate(ucs):
        col = i % 2
        row = i // 2
        left = Inches(0.4 + col * 6.45)
        top = Inches(1.35 + row * 2.75)
        add_round_rect(s, left, top, Inches(6.25), Inches(2.55), CARD)
        add_textbox(s, left + Inches(0.2), top + Inches(0.12), Inches(3.4), Inches(0.35), title, size=13, bold=True, color=TEAL)
        add_textbox(s, left + Inches(0.2), top + Inches(0.48), Inches(3.4), Inches(0.55), outcome, size=14, bold=True, color=NAVY)
        add_textbox(s, left + Inches(0.2), top + Inches(1.15), Inches(3.4), Inches(1.1), detail, size=12, color=MUTED)
        thumb = shots / shot
        if thumb.exists():
            s.shapes.add_picture(str(thumb), left + Inches(3.7), top + Inches(0.25), width=Inches(2.35), height=Inches(2.05))
    footer(s, 5, total)

    # --- 6 Hero context chat ---
    s = new_slide(prs)
    header_bar(s, "CONTEXT CHAT", "Governed answer — evidence, lineage, audit")
    picture_fit(s, shots / "06-ask-hero.png", Inches(0.45), Inches(1.35), Inches(7.6), Inches(5.4))
    add_round_rect(s, Inches(8.3), Inches(1.35), Inches(4.55), Inches(5.4), CARD)
    add_textbox(s, Inches(8.55), Inches(1.55), Inches(4.1), Inches(0.4), "Hero answer (UC-1)", size=15, bold=True, color=NAVY)
    bullets = [
        "Decision: REFER",
        "Utilization: 0.8234 (82.3%)",
        "Headroom: AED 8,827,500",
        "Context: CTX-CPTY-LIMIT-001",
        "Intent: INT-PREDEAL-LIMIT-CHECK",
        "Evidence: rules + gold query",
        "Lineage → hero_scenarios.json",
        "Audit id on every answer",
        "Human approval handoff for refer",
    ]
    add_paragraphs(s, Inches(8.55), Inches(2.15), Inches(4.1), Inches(4.3), bullets, size=13, bullet=True)
    footer(s, 6, total)

    # --- 7 Governed medallion + KPs ---
    s = new_slide(prs)
    header_bar(s, "GOVERNANCE", "Medallion quality, quarantine, knowledge products")
    picture_fit(s, shots / "08-medallion.png", Inches(0.4), Inches(1.3), Inches(6.2), Inches(3.35))
    picture_fit(s, shots / "11-knowledge.png", Inches(6.8), Inches(1.3), Inches(6.1), Inches(3.35))
    metrics = [
        "Bronze 26 tbl / 4,226 rows  ·  Silver 17 / 6,517  ·  Gold 32 / 8,736  ·  Quarantine 215 rows",
        "DQ overall ~0.9156 — duplicate FX swap booking and invalid pairs quarantined, not silently passed",
        "5 approved Knowledge Products · 4 published Enterprise Contexts ready for chat runtime",
    ]
    add_paragraphs(s, Inches(0.5), Inches(4.9), Inches(12.3), Inches(1.85), metrics, size=13, bullet=True)
    footer(s, 7, total)

    # --- 8 Agents + private AI + connectors ---
    s = new_slide(prs)
    header_bar(s, "ENTERPRISE READY", "Portable agents · private AI · meet-them-where-they-are connectors")
    picture_fit(s, shots / "13-connectors.png", Inches(0.35), Inches(1.25), Inches(4.15), Inches(3.45))
    picture_fit(s, shots / "14-agents.png", Inches(4.6), Inches(1.25), Inches(4.15), Inches(3.45))
    picture_fit(s, shots / "15-ai.png", Inches(8.85), Inches(1.25), Inches(4.15), Inches(3.45))
    notes = [
        "10 simulated connectors (Axon, IDQ, Atlan, Collibra, Alation, Cloudera, Unity Catalog, Sqoop, Oracle 26ai, Confluent)",
        "9 portable agents with MCP-style tool allow-lists — export toward Genie / ADK / LangGraph; high-impact actions need approval",
        "Private AI: no data leaves the bank — deterministic local LLM by default; optional Ollama; local ML stubs for MTM anomaly & funding",
    ]
    add_paragraphs(s, Inches(0.5), Inches(4.9), Inches(12.3), Inches(1.85), notes, size=12, bullet=True)
    footer(s, 8, total)

    # --- 9 Rollout / next steps ---
    s = new_slide(prs)
    header_bar(s, "NEXT STEPS", "From demo to Mashreq rollout conversation")
    steps = [
        ("1. Align", "Map Option B landing zones — cloud gold products vs restricted Oracle plane"),
        ("2. Prioritize", "Start with Counterparty Limit + FX PnL contexts (highest demo clarity)"),
        ("3. Connect", "Wire real Axon / Collibra / Unity Catalog inventory via connectors pattern"),
        ("4. Govern", "Operationalize KP review + context publish as change-controlled assets"),
        ("5. Scale agents", "Deploy portable agents with in-bank LLM residency and human approval"),
    ]
    for i, (num, text) in enumerate(steps):
        top = Inches(1.4 + i * 0.9)
        add_round_rect(s, Inches(0.55), top, Inches(12.2), Inches(0.78), CARD)
        add_textbox(s, Inches(0.8), top + Inches(0.2), Inches(1.4), Inches(0.4), num, size=16, bold=True, color=TEAL)
        add_textbox(s, Inches(2.4), top + Inches(0.22), Inches(10), Inches(0.4), text, size=15, color=NAVY)
    add_textbox(
        s,
        Inches(0.55),
        Inches(6.35),
        Inches(12.2),
        Inches(0.4),
        "Runbook: docs/demo/DEMO_PLAN.md  ·  Start: make demo  ·  UI http://127.0.0.1:3000",
        size=12,
        color=MUTED,
    )
    footer(s, 9, total)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"Wrote {OUT_PPTX}")
    print(f"Screenshots from {shots}")
    return OUT_PPTX


if __name__ == "__main__":
    build()
