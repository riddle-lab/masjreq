"""Deterministic intent classification for the four demo use cases."""

from __future__ import annotations

import re
from dataclasses import dataclass

from data360.domain.ids import USE_CASE_CONTEXT, UseCaseId


@dataclass(frozen=True)
class ClassifiedIntent:
    use_case_id: UseCaseId
    context_id: str
    intent_id: str
    confidence: str
    rationale: str


_PATTERNS: list[tuple[UseCaseId, str, list[str]]] = [
    (
        UseCaseId.CPTY_LIMIT,
        "INT-PREDEAL-LIMIT-CHECK",
        [
            r"headroom",
            r"limit",
            r"fx\s*swap",
            r"bank\s*x",
            r"bank\s*y",
            r"utilization",
            r"exposure",
            r"counterparty",
        ],
    ),
    (
        UseCaseId.CREDIT_DECISION,
        "INT-PERSONAL-LOAN-UNDERWRITE",
        [
            r"credit",
            r"loan",
            r"cust[-_]?ret[-_]?5501",
            r"cust_5501",
            r"eligible",
            r"underwrit",
            r"application",
            r"dti",
            r"bureau",
        ],
    ),
    (
        UseCaseId.FUNDING_LIQUIDITY,
        "INT-DAILY-FUNDING-PLAN",
        [
            r"surplus",
            r"liquidity",
            r"funding",
            r"\blcr\b",
            r"place\b",
            r"nostro",
            r"gap",
            r"hqla",
            r"overnight",
        ],
    ),
    (
        UseCaseId.FX_DAILY_PNL,
        "INT-EXPLAIN-PNL-MOVE",
        [
            r"pnl",
            r"p&l",
            r"usd\s*/?\s*aed",
            r"desk",
            r"attribution",
            r"unrealized",
            r"realized",
            r"fx\s+pnl",
        ],
    ),
]


def classify(
    question: str,
    *,
    use_case_id: str | None = None,
    context_id: str | None = None,
) -> ClassifiedIntent:
    if use_case_id:
        try:
            uc = UseCaseId(use_case_id)
            intent_id = next(i for u, i, _ in _PATTERNS if u == uc)
            return ClassifiedIntent(
                use_case_id=uc,
                context_id=context_id or USE_CASE_CONTEXT[uc],
                intent_id=intent_id,
                confidence="high",
                rationale=f"Explicit use_case_id={use_case_id}",
            )
        except (ValueError, StopIteration):
            pass

    if context_id:
        for uc, ctx in USE_CASE_CONTEXT.items():
            if ctx == context_id:
                intent_id = next(i for u, i, _ in _PATTERNS if u == uc)
                return ClassifiedIntent(
                    use_case_id=uc,
                    context_id=context_id,
                    intent_id=intent_id,
                    confidence="high",
                    rationale=f"Explicit context_id={context_id}",
                )

    q = question.lower()
    best: tuple[int, UseCaseId, str] | None = None
    for uc, intent_id, patterns in _PATTERNS:
        score = sum(1 for p in patterns if re.search(p, q, flags=re.I))
        if best is None or score > best[0]:
            best = (score, uc, intent_id)

    if best is None or best[0] == 0:
        # Default to counterparty limit as primary demo hero
        uc = UseCaseId.CPTY_LIMIT
        return ClassifiedIntent(
            use_case_id=uc,
            context_id=USE_CASE_CONTEXT[uc],
            intent_id="INT-PREDEAL-LIMIT-CHECK",
            confidence="low",
            rationale="No strong keyword match; defaulted to counterparty limit context",
        )

    score, uc, intent_id = best
    return ClassifiedIntent(
        use_case_id=uc,
        context_id=USE_CASE_CONTEXT[uc],
        intent_id=intent_id,
        confidence="high" if score >= 2 else "medium",
        rationale=f"Keyword score={score} for {uc.value}",
    )
