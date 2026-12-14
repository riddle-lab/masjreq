"""Generate rough but realistic policy / enterprise documents with intentional conflicts."""

from __future__ import annotations

from pathlib import Path

from data360.simdata.doc_formats import write_docx, write_pdf, write_txt


def generate_documents(root: Path) -> list[str]:
    """Write PDF/DOCX/TXT under data/docs/. Returns relative paths."""
    docs = root / "docs"
    written: list[Path] = []

    # --- Counterparty Limit Framework v1 (outdated) and v2 (current) ---
    v1_paras = [
        "Document ID: POL-CPTY-LIMIT-2024-v1 | Owner: Market Risk | Effective: 2024-01-15 | Status: SUPERSEDED",
        "Purpose: Define counterparty limit setting, monitoring and breach handling for treasury products.",
        "Terminology in this version uses 'Unused Capacity' for remaining limit.",
        "Decision thresholds: utilization below 75% Approve; 75% to 100% Refer to Credit Officer; "
        "above 100% Block unless temporary excess is approved.",
        "Exposure = MTM + add-on. Collateral is ignored unless CSA is fully documented.",
        "Tenor buckets: ON, 1W, 1M, 3M, 6M, 1Y, 2Y, 5Y (desk convention).",
        "Note: This version is retained for change-monitoring demos and must not be treated as authoritative.",
    ]
    written.append(
        write_pdf(
            docs / "policies" / "counterparty_limit_framework_v1.pdf",
            "Counterparty Limit Framework — Version 1.0 (SUPERSEDED)",
            v1_paras,
        )
    )

    v2_paras = [
        "Document ID: POL-CPTY-LIMIT-2026-v2 | Owner: Treasury Risk | Effective: 2026-06-01 | Status: AUTHORITATIVE",
        "Supersedes: POL-CPTY-LIMIT-2024-v1. Change summary: raise refer band start to 80%; "
        "require netting of eligible CSA collateral; align product taxonomy to FX_DERIV / MM / IRS / REPO.",
        "Terminology: prefer 'Available Headroom' (= Limit − Net Exposure). Legacy phrase "
        "'Unused Capacity' may still appear in desk notes.",
        "Net Exposure = Current MTM + Potential Future Exposure − Eligible Collateral Held.",
        "PFE = Notional (AED equivalent) × product PFE factor (FX swap default 0.10 unless product schedule says otherwise).",
        "Decision matrix (enterprise): utilization < 80% → Approve; 80%–100% → Refer; >100% → Block "
        "unless an approved temporary excess exception exists.",
        "CONFIDENTIAL — Internal use. Overlaps with desk guideline DXB-FX-LIMIT-NOTE which still "
        "quotes an 85% refer threshold; enterprise policy prevails for pre-deal checks.",
        "Ownership: Treasury Risk is policy owner; Market Risk retains monitoring dashboards. "
        "Both groups historically claimed stewardship — resolve via governance committee.",
    ]
    written.append(
        write_docx(
            docs / "policies" / "counterparty_limit_framework_v2.docx",
            "Counterparty Limit Framework — Version 2.0",
            v2_paras,
        )
    )
    written.append(
        write_txt(
            docs / "policies" / "counterparty_limit_framework_v2.txt",
            "Counterparty Limit Framework — Version 2.0 (text extract)",
            v2_paras,
        )
    )

    # --- Desk guideline with CONFLICTING threshold ---
    desk_paras = [
        "DXB FX Desk Operating Note — Limit Checks (informal)",
        "Owner: FX Desk Head (Omar R.) | Last updated: 2025-11-02 | Not a Board policy",
        "For speed, dealers may treat utilization under 85% as clear-to-trade without referral. "
        "Above 85% ping the credit officer chat channel.",
        "Uses the phrase 'spare limit' interchangeably with headroom.",
        "This note CONFLICTS with enterprise Counterparty Limit Framework v2 (80% refer). "
        "Conflict is intentional for KP extraction / conflict-handling demos.",
    ]
    written.append(
        write_txt(
            docs / "guidelines" / "dxb_fx_desk_limit_note.txt",
            "DXB FX Desk Limit Note",
            desk_paras,
        )
    )

    # --- Exposure methodology ---
    written.append(
        write_pdf(
            docs / "policies" / "exposure_methodology_mtm_pfe.pdf",
            "Exposure Methodology — MTM and PFE",
            [
                "Owner: Market Risk Methodology | Doc: METH-EXP-2026-01",
                "Mark-to-market uses official EOD mid curves (SOFR / EIBOR / FIBOR as applicable).",
                "Late EOD files must be flagged; provisional MTM cannot support binding limit decisions.",
                "PFE factors: FX spot 0.02; FX forward/swap 0.10; IRS 0.08; Repo 0.05; Bond/Sukuk 0.06.",
                "Currency conversion to AED uses Bloomberg USD/AED mid at valuation cut-off.",
                "Duplicate bookings across FMC and MT5 must be de-duplicated before exposure aggregation.",
            ],
        )
    )

    # --- Exception and approval matrix ---
    written.append(
        write_docx(
            docs / "policies" / "exception_approval_matrix.docx",
            "Exception and Approval Matrix — Temporary Excess",
            [
                "Owner: Credit Risk Governance | Doc: POL-EXC-2026-03",
                "Temporary excess above limit requires: (1) business justification, "
                "(2) tenor ≤ 5 business days unless ALCO approves longer, "
                "(3) dual approval — Desk Head + Credit Officer; above 110% utilization also CRO.",
                "Breach without approved exception → Block new risk; existing trades monitored for unwind plan.",
                "Audit: every exception logged with KP reference KP-CPTY-EXCEPTION-TEMP-EXCESS.",
                "Overlapping ownership note: Operational Risk also maintains a generic exception SOP; "
                "treasury temporary excess follows THIS matrix.",
            ],
        )
    )

    # --- Collateral / CSA rules ---
    written.append(
        write_pdf(
            docs / "policies" / "collateral_csa_rules.pdf",
            "Collateral and CSA Rules",
            [
                "Owner: Collateral Management | Doc: POL-CSA-2026-02",
                "Eligible collateral: cash AED/USD, UAE Level-1 HQLA. Haircuts per schedule Annex A.",
                "Independent Amount and Threshold must be populated on every CSA. Null threshold "
                "invalidates collateral credit for limit headroom.",
                "Margin held reduces Net Exposure only when valuation agent confirms same-day.",
                "Missing CSA documentation → treat collateral as zero for pre-deal checks.",
            ],
        )
    )

    # --- Liquidity Risk Policy ---
    written.append(
        write_pdf(
            docs / "policies" / "liquidity_risk_policy.pdf",
            "Liquidity Risk Policy — LCR / NSFR / HQLA",
            [
                "Owner: ALM / Treasury | Doc: POL-LIQ-2026-01",
                "LCR minimum regulatory 100%; internal buffer target 110% of net outflows.",
                "NSFR minimum 100%; monitor available stable funding vs required stable funding monthly.",
                "HQLA Level-1 preferred; encumbered assets excluded. Missing encumbrance flags "
                "force conservative treatment (assume encumbered).",
                "Funding strategy: place overnight surplus only with approved counterparties within line; "
                "do not place if LCR headroom would fall below buffer target.",
                "Uses both 'liquidity coverage headroom' and 'LCR spare' in annex tables (inconsistent terms).",
            ],
        )
    )

    # --- Contingency funding plan ---
    written.append(
        write_docx(
            docs / "policies" / "contingency_funding_plan.docx",
            "Contingency Funding Plan",
            [
                "Owner: Treasury ALCO Secretariat | Doc: CFP-2026-01",
                "Triggers: LCR < 105% projected, unexplained nostro/GL cash break > AED 1m, "
                "or market closure on key funding currencies.",
                "Actions: draw contingent lines, repo HQLA, escalate to ALCO within 2 hours, "
                "restrict non-essential FX expansion.",
                "Playbooks reference KP-LIQUIDITY-CONTINGENCY.",
            ],
        )
    )

    # --- Funding strategy rules (short TXT) ---
    written.append(
        write_txt(
            docs / "policies" / "funding_strategy_rules.txt",
            "Funding Strategy Rules",
            [
                "Owner: Money Market Desk | Doc: RULE-FUND-2026",
                "If AED surplus at maturity and LCR ≥ buffer: prefer overnight placement.",
                "If gap in 1W–1M bucket: borrow via MM or repo before FX swap funding unless cheaper "
                "all-in after limit check.",
                "FIBOR vs SOFR mix in curve files must be normalized before pricing.",
            ],
        )
    )

    # --- FX trading limits and PnL control ---
    written.append(
        write_pdf(
            docs / "policies" / "fx_trading_limits_pnl_control.pdf",
            "FX Trading Limits and Daily PnL Control Policy",
            [
                "Owner: FX Market Risk | Doc: POL-FX-PNL-2026",
                "Daily stop / explain threshold: desk PnL move ≥ AED 1.0m absolute requires attribution pack.",
                "Realized and unrealized PnL must reconcile to Flexcube GL within AED 50k tolerance; "
                "residual to 'Other' bucket with commentary.",
                "Parallel bookings in TradeNet and FMC without cancel link are double-count defects.",
                "Valuation policy: official 16:00 Dubai cut-off; skewed snapshots flagged.",
            ],
        )
    )

    # --- Credit Risk Policy + Credit decision policy ---
    written.append(
        write_pdf(
            docs / "policies" / "credit_risk_policy.pdf",
            "Credit Risk Policy",
            [
                "Owner: Credit Risk | Doc: POL-CR-2026-01",
                "Retail and corporate credit decisions follow product policies and bureau overlays.",
                "Key principles: affordability (DTI), capacity, character, collateral when secured.",
                "Fraud rules and manual review exceptions are separate controlled documents.",
            ],
        )
    )
    written.append(
        write_docx(
            docs / "policies" / "credit_decision_policy.docx",
            "Credit Decision Policy — Personal Loan Thresholds",
            [
                "Owner: Retail Credit | Doc: POL-CR-PL-2026-04",
                "Product: Personal Loan AED. Hero demo applicant CUST-RET-5501 / CUST_5501.",
                "Approve if: bureau score ≥ 700 AND internal score ≥ 720 AND DTI ≤ 0.45 AND "
                "no fraud flag AND employment status present.",
                "Refer if score band 650–699 or DTI 0.45–0.55 or missing employment.",
                "Decline if score < 650 or DTI > 0.55 or active fraud signal.",
                "Income currency must be AED; USD income convert at official mid — mixed currency "
                "applications require manual review.",
                "Threshold conflict note: older branch flyer still says DTI max 0.50 — superseded.",
            ],
        )
    )
    written.append(
        write_txt(
            docs / "guidelines" / "personal_loan_branch_flyer_outdated.txt",
            "Personal Loan Branch Flyer (OUTDATED)",
            [
                "Marketing one-pager 2024 — DTI maximum 50% (0.50). Do not use for underwriting.",
                "Conflicts with POL-CR-PL-2026-04 (DTI ≤ 0.45 approve band).",
            ],
        )
    )

    # --- Fraud rules ---
    written.append(
        write_txt(
            docs / "policies" / "credit_fraud_rules.txt",
            "Credit Fraud Rules",
            [
                "Owner: Fraud Risk | Doc: RULE-FRAUD-RET-2026",
                "Hard stop: velocity of >3 applications in 7 days for same CIF.",
                "Soft flag: bureau inquiries ≥ 4 in 90 days → manual review.",
                "Duplicate application IDs must collapse to earliest submission.",
            ],
        )
    )

    # --- Regulatory guideline extracts (messy) ---
    written.append(
        write_pdf(
            docs / "regulatory" / "uae_liquidity_guideline_extract.pdf",
            "Regulatory Guideline Extract — Liquidity (abridged, non-official)",
            [
                "DEMO ONLY — paraphrased extract for KP grounding, not legal advice.",
                "LCR and NSFR frameworks require daily/period monitoring and contingency funding plans.",
                "HQLA definitions emphasize unencumbered Level-1 assets.",
                "Institutions should demonstrate limit frameworks for counterparty and market risk.",
            ],
        )
    )
    written.append(
        write_txt(
            docs / "regulatory" / "internal_memo_reg_mapping.txt",
            "Internal Memo — Reg to Policy Mapping",
            [
                "Maps POL-LIQ-2026-01 and CFP-2026-01 to regulatory liquidity expectations.",
                "Also incorrectly lists Market Risk as owner of POL-CPTY-LIMIT-2026-v2 "
                "(ownership overlap / error for conflict demo).",
            ],
        )
    )

    return [str(p.relative_to(root)).replace("\\", "/") for p in written]
