"""Deterministic rule-based / heuristic KP extractor (no external API)."""

from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime

from data360.domain.knowledge import (
    ConfidenceScore,
    DecisionFlow,
    DecisionFlowStep,
    DerivedTerm,
    EntityAttribute,
    FinalDecisionLogic,
    GovernanceMeta,
    KnowledgeException,
    KnowledgeProduct,
    KnowledgeRule,
    RuleFailure,
    SourceEvidence,
    ThresholdLimit,
)
from data360.knowledge.documents import StoredDocument, document_full_text
from data360.knowledge.extractor.base import (
    ExtractionManifest,
    ExtractionResult,
    ProposedKpBoundary,
)

# Stable KP templates keyed by topical signals in policy text
_TOPIC_CATALOG: list[dict[str, object]] = [
    {
        "id": "KP-CPTY-LIMIT-HEADROOM",
        "name": "Counterparty limit headroom",
        "domain": "treasury",
        "sub_domain": "limits",
        "signals": [
            r"counterparty\s+limit",
            r"limit\s+headroom",
            r"utilization",
            r"approve.*refer.*block",
            r"available\s+headroom",
        ],
        "owner": "Treasury Risk",
        "bu": "Treasury",
        "use_cases": ["UC-CPTY-LIMIT"],
        "decisions": ["approve", "refer", "block"],
        "entities": [
            ("Counterparty", ["legal_name", "golden_id", "rating"]),
            ("Limit", ["product", "tenor", "limit_aed"]),
            ("Exposure", ["mtm_aed", "pfe_aed", "net_exposure"]),
        ],
        "keywords": ["limit", "headroom", "exposure", "utilization", "counterparty"],
        "synonyms": ["credit line", "facility limit", "available capacity"],
        "default_rules": [
            (
                "R1",
                "Utilization below amber threshold",
                "If limit utilization is below 80%, the proposed trade may be approved.",
                "approve",
                "Utilization within policy band",
            ),
            (
                "R2",
                "Utilization in refer band",
                "If limit utilization is between 80% and 100%, refer to a credit officer before booking.",
                "refer",
                "Utilization requires supervisory review",
            ),
            (
                "R3",
                "Utilization breach",
                "If limit utilization exceeds 100% and no approved temporary excess exists, block the trade.",
                "block",
                "Limit breach without exception",
            ),
        ],
        "thresholds": [
            ("utilization_amber", "0.80", "ratio", "Refer band starts at 80% utilization"),
            ("utilization_hard", "1.00", "ratio", "Hard block above 100% without exception"),
        ],
        "exceptions": [
            (
                "Temporary excess",
                "An approved temporary excess exception is in force for the counterparty and tenor.",
                "If the exception has expired or is not approved, apply hard block.",
                "refer",
            )
        ],
        "derived": [
            (
                "Available Headroom",
                "Remaining capacity under the limit after net exposure.",
                "limit_aed - (mtm_aed + pfe_aed - collateral_aed)",
                ["limit_aed", "mtm_aed", "pfe_aed", "collateral_aed"],
            ),
            (
                "Limit Utilization %",
                "Net exposure as a share of the limit.",
                "net_exposure / limit_aed",
                ["net_exposure", "limit_aed"],
            ),
        ],
        "flow": ["compute_exposure", "apply_collateral", "compare_limit", "decide"],
    },
    {
        "id": "KP-CREDIT-DECISION",
        "name": "Credit decision — personal loan",
        "domain": "credit",
        "sub_domain": "underwriting",
        "signals": [
            r"credit\s+decision",
            r"personal\s+loan",
            r"debt[- ]to[- ]income|DTI",
            r"bureau\s+score",
            r"underwrit",
        ],
        "owner": "Credit Risk",
        "bu": "Credit",
        "use_cases": ["UC-CREDIT-DECISION"],
        "decisions": ["approve", "refer", "decline"],
        "entities": [
            ("Applicant", ["customer_id", "income", "employment"]),
            ("Application", ["product", "amount_aed", "tenor"]),
            ("CreditProfile", ["bureau_score", "internal_score", "dti"]),
        ],
        "keywords": ["credit", "personal loan", "DTI", "bureau score", "underwriting"],
        "synonyms": ["loan decision", "credit underwriting", "retail credit"],
        "default_rules": [
            (
                "R1",
                "Minimum bureau score",
                "Decline if bureau score is below the product minimum threshold.",
                "decline",
                "Bureau score below policy minimum",
            ),
            (
                "R2",
                "Debt-to-income gate",
                "If DTI exceeds 45%, refer for manual underwriting; if DTI exceeds 55%, decline.",
                "refer",
                "DTI outside auto-approve band",
            ),
            (
                "R3",
                "Fraud signal",
                "If an active fraud signal is present, route to manual review and do not auto-approve.",
                "refer",
                "Fraud signal requires manual review",
            ),
        ],
        "thresholds": [
            ("bureau_score_min", "650", "score", "Minimum bureau score for personal loans"),
            ("dti_refer", "0.45", "ratio", "DTI refer threshold"),
            ("dti_decline", "0.55", "ratio", "DTI hard decline threshold"),
        ],
        "exceptions": [
            (
                "Manual review override",
                "Credit officer documents compensating factors and obtains dual approval.",
                "Without dual approval the decline/refer decision stands.",
                "approve",
            )
        ],
        "derived": [
            (
                "Debt-to-Income (DTI)",
                "Monthly debt service divided by monthly income.",
                "total_debt_service / monthly_income",
                ["total_debt_service", "monthly_income"],
            )
        ],
        "flow": ["score_applicant", "compute_dti", "check_fraud", "decide"],
    },
    {
        "id": "KP-FUNDING-LIQUIDITY-PLACEMENT",
        "name": "Funding and liquidity placement",
        "domain": "treasury",
        "sub_domain": "liquidity",
        "signals": [
            r"funding",
            r"liquidity",
            r"placement",
            r"LCR",
            r"nostro",
            r"maturity\s+ladder",
        ],
        "owner": "Treasury ALM",
        "bu": "Treasury",
        "use_cases": ["UC-FUNDING-LIQUIDITY"],
        "decisions": ["place_overnight", "borrow", "hold", "escalate"],
        "entities": [
            ("CashPosition", ["nostro_balance", "currency"]),
            ("MaturityLadder", ["tenor_bucket", "gap_aed"]),
            ("HQLA", ["hqla_aed", "encumbered"]),
        ],
        "keywords": ["funding", "liquidity", "LCR", "placement", "gap"],
        "synonyms": ["cash placement", "funding plan", "liquidity buffer"],
        "default_rules": [
            (
                "R1",
                "Surplus overnight placement",
                "If same-day surplus exceeds the minimum buffer and LCR headroom is above policy, place overnight with an approved counterparty.",
                "place_overnight",
                "Surplus with adequate LCR headroom",
            ),
            (
                "R2",
                "Funding gap",
                "If a tenor bucket shows a funding gap beyond tolerance, borrow to cover or escalate if lines are insufficient.",
                "borrow",
                "Funding gap exceeds tolerance",
            ),
            (
                "R3",
                "LCR buffer breach risk",
                "If projected LCR falls below the internal buffer, hold surplus and escalate to liquidity risk.",
                "escalate",
                "LCR buffer at risk",
            ),
        ],
        "thresholds": [
            ("lcr_internal_buffer", "1.10", "ratio", "Internal LCR buffer above regulatory minimum"),
            ("gap_tolerance_aed", "5000000", "AED", "Per-bucket gap tolerance before action"),
        ],
        "exceptions": [
            (
                "Intraday stress",
                "Liquidity contingency playbook is activated by ALCO chair.",
                "Without contingency activation, standard placement rules apply.",
                "escalate",
            )
        ],
        "derived": [
            (
                "Net cash",
                "Nostros plus expected inflows minus expected outflows.",
                "nostros + expected_in - expected_out",
                ["nostros", "expected_in", "expected_out"],
            ),
            (
                "LCR headroom",
                "HQLA divided by net outflows versus policy buffer.",
                "HQLA / net_outflows",
                ["HQLA", "net_outflows"],
            ),
        ],
        "flow": ["measure_cash", "build_ladder", "check_lcr", "decide_placement"],
    },
    {
        "id": "KP-FX-DAILY-PNL-CONTROLS",
        "name": "FX daily PnL controls",
        "domain": "treasury",
        "sub_domain": "fx_pnl",
        "signals": [
            r"daily\s+P\s*&\s*L|daily\s+PnL|P&L\s+control",
            r"FX\s+(swap|trade|desk)",
            r"attribution",
            r"unrealized",
            r"valuation\s+policy",
        ],
        "owner": "FX Desk Control",
        "bu": "Treasury",
        "use_cases": ["UC-FX-DAILY-PNL"],
        "decisions": ["accept", "investigate", "escalate"],
        "entities": [
            ("FXTrade", ["trade_id", "pair", "notional"]),
            ("PnLAttribution", ["realized", "unrealized", "carry", "other"]),
            ("ValuationRun", ["run_id", "as_of", "rate_source"]),
        ],
        "keywords": ["FX", "PnL", "attribution", "valuation", "desk control"],
        "synonyms": ["daily profit and loss", "MTM PnL", "FX desk PnL"],
        "default_rules": [
            (
                "R1",
                "Attribution residual tolerance",
                "If the unexplained 'Other' attribution bucket exceeds tolerance, investigate before accepting daily PnL.",
                "investigate",
                "Attribution residual above tolerance",
            ),
            (
                "R2",
                "Valuation completeness",
                "Do not accept daily PnL if the EOD valuation run is incomplete or rate snapshot time skew exceeds policy.",
                "escalate",
                "Valuation incomplete or skewed",
            ),
            (
                "R3",
                "Double-count check",
                "If the same economic trade appears in parallel booking systems without a cancel/amend link, escalate for recon.",
                "escalate",
                "Potential double count across systems",
            ),
        ],
        "thresholds": [
            ("attribution_other_tolerance_aed", "50000", "AED", "Max unexplained Other bucket"),
            ("rate_snapshot_skew_minutes", "15", "minutes", "Max rate snapshot time skew"),
        ],
        "exceptions": [
            (
                "Known system outage",
                "Control tower logs a known feed outage and desk head signs off same day.",
                "Without same-day sign-off, escalate residual breaks.",
                "accept",
            )
        ],
        "derived": [
            (
                "Daily PnL",
                "Realized plus unrealized MTM change plus carry.",
                "realized + unrealized_mtm_change + carry",
                ["realized", "unrealized_mtm_change", "carry"],
            )
        ],
        "flow": ["run_valuation", "attribute_pnl", "recon_check", "accept_or_escalate"],
    },
    {
        "id": "KP-CPTY-COLLATERAL-CSA",
        "name": "CSA collateral thresholds",
        "domain": "treasury",
        "sub_domain": "collateral",
        "signals": [r"\bCSA\b", r"collateral", r"margin\s+threshold", r"eligible\s+collateral"],
        "owner": "Treasury Risk",
        "bu": "Treasury",
        "use_cases": ["UC-CPTY-LIMIT"],
        "decisions": ["call_margin", "hold", "escalate"],
        "entities": [("CSA", ["threshold_aed", "mta_aed", "eligible_types"])],
        "keywords": ["CSA", "collateral", "margin", "threshold"],
        "synonyms": ["credit support annex", "margin agreement"],
        "default_rules": [
            (
                "R1",
                "Margin call trigger",
                "If exposure above CSA threshold exceeds minimum transfer amount, issue a margin call.",
                "call_margin",
                "Exposure breached CSA threshold",
            )
        ],
        "thresholds": [
            ("csa_threshold_aed", "1000000", "AED", "Independent amount / threshold"),
            ("mta_aed", "250000", "AED", "Minimum transfer amount"),
        ],
        "exceptions": [],
        "derived": [],
        "flow": ["measure_exposure", "compare_threshold", "issue_call"],
    },
    {
        "id": "KP-CREDIT-FRAUD-RULES",
        "name": "Credit fraud rules",
        "domain": "compliance",
        "sub_domain": "fraud",
        "signals": [
            r"fraud",
            r"velocity",
            r"bureau\s+inquir",
            r"device\s+fingerprint",
            r"synthetic\s+identity",
        ],
        "owner": "Fraud Risk",
        "bu": "Compliance",
        "use_cases": ["UC-CREDIT-DECISION"],
        "decisions": ["clear", "refer", "decline"],
        "entities": [("FraudSignal", ["signal_type", "severity", "source"])],
        "keywords": ["fraud", "velocity", "bureau inquiries", "duplicate application"],
        "synonyms": ["fraud check", "financial crime screen"],
        "default_rules": [
            (
                "R1",
                "Application velocity hard stop",
                "Hard stop when more than 3 applications are submitted in 7 days for the same CIF.",
                "decline",
                "Velocity breach",
            ),
            (
                "R2",
                "Bureau inquiry soft flag",
                "If bureau inquiries are 4 or more in 90 days, route to manual review.",
                "refer",
                "Elevated bureau inquiry velocity",
            ),
        ],
        "thresholds": [
            ("application_velocity_7d", "3", "count", "Max applications in 7 days"),
            ("bureau_inquiries_90d", "4", "count", "Soft flag threshold"),
        ],
        "exceptions": [],
        "derived": [],
        "flow": ["screen", "score_severity", "decide"],
    },
    {
        "id": "KP-CPTY-DESK-LIMIT-NOTE",
        "name": "DXB FX desk limit operating note",
        "domain": "treasury",
        "sub_domain": "limits",
        "signals": [
            r"desk\s+(operating\s+)?note",
            r"85\s*%",
            r"spare\s+limit",
            r"clear-to-trade",
            r"DXB\s+FX\s+Desk",
        ],
        "owner": "FX Desk Head",
        "bu": "Treasury",
        "use_cases": ["UC-CPTY-LIMIT"],
        "decisions": ["approve", "refer"],
        "entities": [("DeskLimitCheck", ["utilization", "spare_limit"])],
        "keywords": ["desk note", "spare limit", "85%", "clear-to-trade"],
        "synonyms": ["spare limit", "informal limit check"],
        "default_rules": [
            (
                "R1",
                "Desk clear-to-trade band",
                "Dealers may treat utilization under 85% as clear-to-trade without referral.",
                "approve",
                "Below desk informal threshold",
            ),
            (
                "R2",
                "Desk referral",
                "Above 85% utilization, ping the credit officer chat channel before booking.",
                "refer",
                "Above desk informal threshold",
            ),
        ],
        "thresholds": [
            ("utilization_amber", "0.85", "ratio", "Informal desk refer threshold (CONFLICTS with enterprise 80%)"),
        ],
        "exceptions": [],
        "derived": [
            (
                "Spare limit",
                "Desk synonym for remaining headroom under the counterparty limit.",
                "limit_aed - net_exposure",
                ["limit_aed", "net_exposure"],
            )
        ],
        "flow": ["check_utilization", "desk_decide"],
    },
]


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _stable_hash(*parts: str) -> str:
    h = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return h[:12]


def _score_topic(text: str, signals: list[str]) -> float:
    hits = 0
    for pattern in signals:
        if re.search(pattern, text, flags=re.IGNORECASE):
            hits += 1
    if not signals:
        return 0.0
    return hits / len(signals)


def _find_snippet(pages: list, pattern: str) -> SourceEvidence:
    regex = re.compile(pattern, re.IGNORECASE | re.DOTALL)
    for page in pages:
        match = regex.search(page.text)
        if match:
            start = max(0, match.start() - 40)
            end = min(len(page.text), match.end() + 120)
            snippet = page.text[start:end].replace("\n", " ").strip()
            return SourceEvidence(
                section=page.section or f"Page {page.page}",
                page=page.page,
                snippet=snippet[:280],
                location=f"p.{page.page}",
            )
    # fallback first page
    if pages:
        return SourceEvidence(
            section=pages[0].section or "Page 1",
            page=pages[0].page,
            snippet=pages[0].text[:200].replace("\n", " ").strip(),
            location=f"p.{pages[0].page}",
        )
    return SourceEvidence()


def _extract_inline_rules(text: str) -> list[tuple[str, str]]:
    """Pull explicitly numbered/bulleted policy rules from free text."""
    found: list[tuple[str, str]] = []
    patterns = [
        re.compile(
            r"(?mi)^(?:rule\s*)?(\d+[a-z]?)[\).:\-]\s+(.+?)(?=\n(?:rule\s*)?\d+[\).:\-]|\n\n|$)"
        ),
        re.compile(r"(?mi)^[-*]\s+((?:If|When|Where)\b.+)$"),
        re.compile(r"(?mi)^(?:R\d+)[:\s]+(.+)$"),
    ]
    for regex in patterns:
        for match in regex.finditer(text):
            if match.lastindex == 2:
                found.append((f"R{match.group(1)}", match.group(2).strip()))
            else:
                found.append((f"RX{len(found) + 1}", match.group(1).strip()))
    # de-dupe by statement
    seen: set[str] = set()
    unique: list[tuple[str, str]] = []
    for rid, stmt in found:
        key = re.sub(r"\s+", " ", stmt.lower())
        if key in seen or len(stmt) < 20:
            continue
        seen.add(key)
        unique.append((rid, stmt[:400]))
    return unique[:12]


def _extract_thresholds_from_text(text: str) -> list[tuple[str, str, str, str]]:
    results: list[tuple[str, str, str, str]] = []
    patterns = [
        (
            r"(?i)(utilization|utili[sz]ation).{0,40}?(?:below|under|<|less than)\s*(\d{1,3})\s*%",
            "utilization_amber",
            "ratio",
            lambda m: f"{float(m.group(2)) / 100:.2f}",
        ),
        (
            r"(?i)(DTI|debt[- ]to[- ]income).{0,40}?(\d{1,3})\s*%",
            "dti_threshold",
            "ratio",
            lambda m: f"{float(m.group(2)) / 100:.2f}",
        ),
        (
            r"(?i)(LCR).{0,30}?(?:above|at least|minimum|>)\s*(\d+(\.\d+)?)",
            "lcr_internal_buffer",
            "ratio",
            lambda m: m.group(2),
        ),
        (
            r"(?i)(bureau|credit)\s*score.{0,40}?(?:minimum|at least|≥|>=)\s*(\d{3})",
            "bureau_score_min",
            "score",
            lambda m: m.group(2),
        ),
        (
            r"(?i)(?:AED|USD)\s*([\d,]+(?:\.\d+)?)\s*(?:threshold|limit|tolerance|buffer)",
            "amount_threshold",
            "AED",
            lambda m: m.group(1).replace(",", ""),
        ),
    ]
    for pattern, name, unit, value_fn in patterns:
        match = re.search(pattern, text)
        if match:
            try:
                value = value_fn(match)
            except (ValueError, IndexError):
                continue
            results.append((name, value, unit, match.group(0)[:160]))
    return results


def _confidence_for(level: str, rationale: str, factors: list[str]) -> ConfidenceScore:
    score_map = {"high": 0.88, "medium": 0.62, "low": 0.34}
    return ConfidenceScore(
        level=level,  # type: ignore[arg-type]
        score=score_map.get(level, 0.5),
        rationale=rationale,
        factors=factors,
    )


class HeuristicExtractor:
    """Tuned deterministic extractor for Mashreq treasury/credit policy docs."""

    name = "heuristic"

    def discover(
        self,
        document: StoredDocument,
        *,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionManifest:
        text = document_full_text(document)
        scored: list[tuple[float, dict[str, object]]] = []
        for topic in _TOPIC_CATALOG:
            if domain and str(topic["domain"]) != domain.lower():
                # still allow weak matches when domain filter set tightly
                pass
            score = _score_topic(text, list(topic["signals"]))  # type: ignore[arg-type]
            if domain and str(topic["domain"]) != domain.lower():
                score *= 0.35
            if document.domain_hint and str(topic["domain"]) == document.domain_hint.lower():
                score += 0.15
            if score >= 0.2:
                scored.append((score, topic))
        scored.sort(key=lambda item: item[0], reverse=True)

        # Ensure at least one proposed KP for demo-ability
        if not scored:
            scored = [(0.25, _TOPIC_CATALOG[0])]

        proposed: list[ProposedKpBoundary] = []
        for score, topic in scored[:4]:
            coverage = []
            for page in document.pages:
                page_score = _score_topic(page.text, list(topic["signals"]))  # type: ignore[arg-type]
                if page_score >= 0.15:
                    coverage.append(f"p.{page.page}:{page.section or 'body'}")
            if not coverage and document.pages:
                coverage = [f"p.1:{document.pages[0].section or 'body'}"]
            pages_hit = [
                p.page
                for p in document.pages
                if _score_topic(p.text, list(topic["signals"])) >= 0.15  # type: ignore[arg-type]
            ]
            level = "high" if score >= 0.6 else "medium" if score >= 0.35 else "low"
            proposed.append(
                ProposedKpBoundary(
                    proposed_id=str(topic["id"]),
                    name=str(topic["name"]),
                    description=(
                        f"Cohesive policy knowledge for {topic['name']} "
                        f"grounded in {document.name}."
                    ),
                    domain=str(topic["domain"]),
                    sub_domain=str(topic["sub_domain"]),
                    source_coverage=coverage[:8],
                    start_page=min(pages_hit) if pages_hit else 1,
                    end_page=max(pages_hit) if pages_hit else document.page_count or 1,
                    confidence=level,
                )
            )

        repeatable_key = _stable_hash(document.fingerprint, config_version, self.name)
        return ExtractionManifest(
            document_id=document.id,
            config_version=config_version,
            proposed_kps=proposed,
            notes=[
                "Boundaries proposed by deterministic heuristic extractor (no external LLM).",
                "Review and confirm boundaries before detailed extraction.",
                f"Repeatability key: {repeatable_key}",
            ],
            repeatable_key=repeatable_key,
        )

    def extract(
        self,
        document: StoredDocument,
        *,
        approved_boundaries: list[ProposedKpBoundary] | None = None,
        config_version: str = "1.0.0",
        domain: str | None = None,
    ) -> ExtractionResult:
        manifest = self.discover(document, config_version=config_version, domain=domain)
        if approved_boundaries is not None:
            allowed = {b.proposed_id for b in approved_boundaries}
            selected = [b for b in manifest.proposed_kps if b.proposed_id in allowed]
            # Preserve reviewer-approved order/ids even if rediscovery differs
            if not selected:
                selected = approved_boundaries
            manifest.proposed_kps = selected

        text = document_full_text(document)
        products: list[KnowledgeProduct] = []
        topic_by_id = {str(t["id"]): t for t in _TOPIC_CATALOG}

        for boundary in manifest.proposed_kps:
            topic = topic_by_id.get(boundary.proposed_id)
            if topic is None:
                continue
            kp = self._build_kp(
                document=document,
                text=text,
                topic=topic,
                boundary=boundary,
                config_version=config_version,
            )
            products.append(kp)

        return ExtractionResult(
            manifest=manifest,
            knowledge_products=products,
            extractor_name=self.name,
        )

    def _build_kp(
        self,
        *,
        document: StoredDocument,
        text: str,
        topic: dict[str, object],
        boundary: ProposedKpBoundary,
        config_version: str,
    ) -> KnowledgeProduct:
        now = _utc_now()
        inline_rules = _extract_inline_rules(text)
        inline_thresholds = _extract_thresholds_from_text(text)

        rules: list[KnowledgeRule] = []
        default_rules = list(topic["default_rules"])  # type: ignore[arg-type]
        for idx, (rid, name, statement, fail_decision, fail_reason) in enumerate(default_rules, start=1):
            evidence = _find_snippet(document.pages, re.escape(name.split()[0]) + r".{0,80}")
            # Prefer inline statement if closely related
            for inline_id, inline_stmt in inline_rules:
                if any(tok.lower() in inline_stmt.lower() for tok in name.split()[:2]):
                    statement = inline_stmt
                    rid = inline_id if inline_id.startswith("R") else rid
                    break
            clarity = "high" if evidence.snippet and len(evidence.snippet) > 40 else "medium"
            if clarity == "medium" and idx == len(default_rules):
                clarity = "low"
            rules.append(
                KnowledgeRule(
                    id=rid,
                    name=name,
                    business_rule=statement,
                    uses=[],
                    keywords=list(topic["keywords"])[:4],  # type: ignore[arg-type]
                    entities=[e[0] for e in topic["entities"]],  # type: ignore[index]
                    sequence=idx,
                    dependencies=[default_rules[idx - 2][0]] if idx > 1 else [],
                    if_rule_fails=RuleFailure(decision=fail_decision, reason=fail_reason),
                    source=SourceEvidence(
                        document_id=document.id,
                        document_name=document.name,
                        document_version=document.version,
                        section=evidence.section,
                        page=evidence.page,
                        snippet=evidence.snippet,
                        location=evidence.location,
                    ),
                    confidence=_confidence_for(
                        clarity,
                        "Source clarity and pattern match against policy language.",
                        [
                            f"source_clarity={clarity}",
                            "extractor=heuristic",
                            "owner_confirmation=pending",
                        ],
                    ),
                )
            )

        # Append leftover unique inline rules as low-confidence candidates
        existing_stmts = {r.business_rule.lower() for r in rules}
        for inline_id, inline_stmt in inline_rules:
            if inline_stmt.lower() in existing_stmts:
                continue
            if len(rules) >= 8:
                break
            evidence = _find_snippet(document.pages, re.escape(inline_stmt[:40]))
            rules.append(
                KnowledgeRule(
                    id=inline_id,
                    name=inline_stmt[:60],
                    business_rule=inline_stmt,
                    sequence=len(rules) + 1,
                    source=SourceEvidence(
                        document_id=document.id,
                        document_name=document.name,
                        document_version=document.version,
                        section=evidence.section,
                        page=evidence.page,
                        snippet=evidence.snippet,
                        location=evidence.location,
                    ),
                    confidence=_confidence_for(
                        "low",
                        "Heuristic-captured free-text rule; needs reviewer confirmation.",
                        ["source_clarity=low", "cross_doc_consistency=unknown"],
                    ),
                )
            )

        thresholds: list[ThresholdLimit] = []
        seen_t: set[str] = set()
        for name, value, unit, desc in list(topic["thresholds"]) + inline_thresholds:  # type: ignore[arg-type]
            if name in seen_t:
                continue
            seen_t.add(name)
            evidence = _find_snippet(document.pages, re.escape(value) if value else name)
            thresholds.append(
                ThresholdLimit(
                    name=name,
                    value=str(value),
                    unit=unit,
                    description=desc,
                    confidence=_confidence_for(
                        "high" if value in text else "medium",
                        "Threshold parsed from policy wording or template defaults.",
                        ["threshold_parse"],
                    ),
                    source=SourceEvidence(
                        document_id=document.id,
                        document_name=document.name,
                        section=evidence.section,
                        page=evidence.page,
                        snippet=evidence.snippet,
                        location=evidence.location,
                    ),
                )
            )

        exceptions: list[KnowledgeException] = []
        for name, applies, fails, decision in topic["exceptions"]:  # type: ignore[misc]
            evidence = _find_snippet(document.pages, r"exception|override|temporary|waiver")
            exceptions.append(
                KnowledgeException(
                    name=name,
                    if_exception_applies=applies,
                    if_exception_fails=fails,
                    decision=decision,
                    confidence=_confidence_for(
                        "medium",
                        "Exception language inferred; confirm with policy owner.",
                        ["exception_ambiguity"],
                    ),
                    source=SourceEvidence(
                        document_id=document.id,
                        document_name=document.name,
                        section=evidence.section,
                        page=evidence.page,
                        snippet=evidence.snippet,
                        location=evidence.location,
                    ),
                )
            )

        derived = [
            DerivedTerm(term=t, definition=d, business_formula=f, uses=u)
            for t, d, f, u in topic["derived"]  # type: ignore[misc]
        ]
        entities = [
            EntityAttribute(entity=e, attributes=attrs)
            for e, attrs in topic["entities"]  # type: ignore[misc]
        ]
        flow_steps = list(topic["flow"])  # type: ignore[arg-type]
        nodes = []
        for i, step in enumerate(flow_steps):
            nodes.append(
                DecisionFlowStep(
                    id=f"S{i + 1}",
                    label=step.replace("_", " ").title(),
                    description=step,
                    next_steps=[f"S{i + 2}"] if i + 1 < len(flow_steps) else [],
                )
            )

        low_rules = sum(1 for r in rules if r.confidence.level == "low")
        overall = "high"
        if low_rules:
            overall = "low"
        elif any(r.confidence.level == "medium" for r in rules):
            overall = "medium"

        # Deterministic identity: same doc fingerprint + config + template id
        identity_suffix = _stable_hash(document.fingerprint, config_version, str(topic["id"]))
        # Keep canonical IDs for known templates (repeatability of identity)
        kp_id = str(topic["id"])

        requires_supervisor = overall == "low" or any(
            r.confidence.level == "low" for r in rules
        )

        governance = GovernanceMeta(
            owner=str(topic["owner"]),
            owning_function=str(topic["owner"]),
            steward=str(topic["owner"]),
            business_unit=str(topic["bu"]),
            status="ready_for_review",
            version="0.1.0",
            created_at=now,
            created_by="heuristic_extractor",
            last_changed_at=now,
            last_changed_by="heuristic_extractor",
            review_cadence="12_months",
            expiry_date="2027-12-14",
            effective_from="2026-12-14",
            authoritative=False,
            requires_supervisor=requires_supervisor,
        )

        return KnowledgeProduct(
            id=kp_id,
            name=str(topic["name"]),
            domain=str(topic["domain"]),
            sub_domain=str(topic["sub_domain"]),
            category=str(topic["sub_domain"]),
            taxonomy=[str(topic["domain"]), str(topic["sub_domain"])],
            description=boundary.description,
            business_summary=(
                f"{topic['name']}: policy rules, thresholds and exceptions extracted from "
                f"{document.name} for governed decisioning."
            ),
            status="ready_for_review",
            version="0.1.0",
            owner=str(topic["owner"]),
            business_unit=str(topic["bu"]),
            confidence_overall=overall,  # type: ignore[arg-type]
            keywords=list(topic["keywords"]),  # type: ignore[arg-type]
            synonyms=list(topic["synonyms"]),  # type: ignore[arg-type]
            entities=entities,
            derived_terms=derived,
            decisions_supported=list(topic["decisions"]),  # type: ignore[arg-type]
            rules=rules,
            thresholds_and_limits=thresholds,
            exceptions=exceptions,
            decision_flow=DecisionFlow(source="extracted", steps=flow_steps, nodes=nodes),
            final_decision_logic=FinalDecisionLogic(
                decision_order=list(topic["decisions"]),  # type: ignore[arg-type]
                possible_decisions=list(topic["decisions"]),  # type: ignore[arg-type]
            ),
            required_data_inputs=[
                attr for _, attrs in topic["entities"] for attr in attrs  # type: ignore[misc]
            ],
            source=SourceEvidence(
                document_id=document.id,
                document_name=document.name,
                document_version=document.version,
                section=boundary.source_coverage[0] if boundary.source_coverage else "",
                page=boundary.start_page,
                snippet=document.pages[0].text[:200] if document.pages else "",
                location=f"p.{boundary.start_page}-{boundary.end_page}",
            ),
            source_sections=[
                SourceEvidence(
                    document_id=document.id,
                    document_name=document.name,
                    section=c,
                    location=c,
                )
                for c in boundary.source_coverage
            ],
            governance=governance,
            confidence=_confidence_for(
                overall,
                f"Overall confidence from rule-level scores; repeatability token {identity_suffix}.",
                [
                    f"boundary_confidence={boundary.confidence}",
                    f"low_rules={low_rules}",
                    "awaiting_owner_confirmation",
                ],
            ),
            config_version=config_version,
            extractor=self.name,
            source_fingerprint=document.fingerprint,
            use_cases=list(topic["use_cases"]),  # type: ignore[arg-type]
        )
