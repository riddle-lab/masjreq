"""Deterministic KP/DP/binding recommendations (keyword + synonym + attribute match)."""

from __future__ import annotations

from data360.contexts.fixtures import (
    DP_SYNONYMS,
    KP_SYNONYMS,
    attribute_index,
    get_dp,
    get_kp,
    list_dps,
    list_kps,
)
from data360.domain.contexts import Binding, Recommendation


def _score_text(haystack: str, needles: list[str]) -> int:
    h = haystack.lower()
    return sum(1 for n in needles if n and n.lower() in h)


def _confidence(score: int) -> str:
    if score >= 3:
        return "high"
    if score >= 1:
        return "medium"
    return "low"


def recommend_kps(
    *, intent_text: str = "", domain: str | None = None, limit: int = 8
) -> list[Recommendation]:
    tokens = [t for t in intent_text.lower().replace("/", " ").split() if len(t) > 2]
    out: list[Recommendation] = []
    for kp in list_kps(domain=domain, status="published"):
        blob = " ".join([kp.name, kp.business_summary, " ".join(kp.keywords)])
        syn = KP_SYNONYMS.get(kp.id, [])
        score = _score_text(blob, tokens) + _score_text(" ".join(syn), tokens) + (
            2 if domain and kp.domain == domain else 0
        )
        if not tokens and domain and kp.domain == domain:
            score = max(score, 2)
        if score <= 0 and tokens:
            continue
        out.append(
            Recommendation(
                kind="kp",
                id=kp.id,
                label=kp.name,
                confidence=_confidence(score),  # type: ignore[arg-type]
                rationale=f"Matched keywords/synonyms for intent (score={score})",
                payload={"version": kp.version, "domain": kp.domain, "score": score},
            )
        )
    out.sort(key=lambda r: {"high": 0, "medium": 1, "low": 2}[r.confidence])
    return out[:limit]


def recommend_dps(
    *, intent_text: str = "", domain: str | None = None, limit: int = 8
) -> list[Recommendation]:
    tokens = [t for t in intent_text.lower().replace("/", " ").split() if len(t) > 2]
    out: list[Recommendation] = []
    for dp in list_dps(domain=domain):
        terms = " ".join(a.business_term for a in dp.attributes)
        blob = " ".join([dp.name, dp.description, terms])
        syn = DP_SYNONYMS.get(dp.id, [])
        score = _score_text(blob, tokens) + _score_text(" ".join(syn), tokens)
        if not tokens and domain and dp.domain == domain:
            score = max(score, 2)
        if score <= 0 and tokens:
            continue
        out.append(
            Recommendation(
                kind="dp",
                id=dp.id,
                label=dp.name,
                confidence=_confidence(score),  # type: ignore[arg-type]
                rationale=f"Matched DP attributes/synonyms (score={score})",
                payload={"version": dp.version, "domain": dp.domain, "score": score},
            )
        )
    out.sort(key=lambda r: {"high": 0, "medium": 1, "low": 2}[r.confidence])
    return out[:limit]


def recommend_bindings(
    *,
    kp_ids: list[str],
    intent_id: str,
    dp_ids: list[str] | None = None,
) -> list[Recommendation]:
    """Suggest bindings by matching KP terms to DP attribute business definitions."""
    index = attribute_index()
    allowed_dps = set(dp_ids) if dp_ids else None
    out: list[Recommendation] = []
    for kp_id in kp_ids:
        kp = get_kp(kp_id)
        if not kp:
            continue
        terms: list[str] = []
        for rule in kp.rules:
            terms.extend(rule.get("uses") or [])
        # derived_terms not on foundation model — use rule uses only
        for term in dict.fromkeys(terms):
            hit = index.get(term.lower())
            if hit and (allowed_dps is None or hit["dp_id"] in allowed_dps):
                binding = Binding(
                    id=f"REC-{kp_id}-{term}".replace(" ", "-").upper()[:64],
                    intent_id=intent_id,
                    binding_type="direct",
                    kp_id=kp_id,
                    term=term,
                    dp_id=hit["dp_id"],
                    attributes=[hit["attribute"]],
                    confidence="high",
                    status="draft",
                )
                out.append(
                    Recommendation(
                        kind="binding",
                        id=binding.id,
                        label=f"{term} → {hit['dp_id']}.{hit['attribute']}",
                        confidence="high",
                        rationale="Exact business_term / attribute definition match",
                        payload=binding.model_dump(),
                    )
                )
            else:
                # Try synonym-ish: first word match across DPs
                matched = False
                for dp in list_dps():
                    if allowed_dps and dp.id not in allowed_dps:
                        continue
                    for attr in dp.attributes:
                        if term.lower().split()[0] in attr.business_term.lower():
                            binding = Binding(
                                id=f"REC-{kp_id}-{attr.name}".upper()[:64],
                                intent_id=intent_id,
                                binding_type="direct",
                                kp_id=kp_id,
                                term=term,
                                dp_id=dp.id,
                                attributes=[attr.name],
                                confidence="medium",
                                status="draft",
                            )
                            out.append(
                                Recommendation(
                                    kind="binding",
                                    id=binding.id,
                                    label=f"{term} → {dp.id}.{attr.name}",
                                    confidence="medium",
                                    rationale="Partial keyword match on attribute definition",
                                    payload=binding.model_dump(),
                                )
                            )
                            matched = True
                            break
                    if matched:
                        break
                if not matched:
                    out.append(
                        Recommendation(
                            kind="binding",
                            id=f"REC-KO-{kp_id}-{term}".replace(" ", "-").upper()[:64],
                            label=f"{term} (knowledge-only)",
                            confidence="low",
                            rationale="No DP attribute match — suggest knowledge-only designation",
                            payload={
                                "intent_id": intent_id,
                                "binding_type": "knowledge_only",
                                "kp_id": kp_id,
                                "term": term,
                                "confidence": "low",
                                "status": "draft",
                            },
                        )
                    )
    return out


def recommend_for_context_text(
    text: str, domain: str | None = None
) -> dict[str, list[Recommendation]]:
    kps = recommend_kps(intent_text=text, domain=domain)
    dps = recommend_dps(intent_text=text, domain=domain)
    bindings: list[Recommendation] = []
    if kps:
        bindings = recommend_bindings(
            kp_ids=[k.id for k in kps[:4]],
            intent_id="INT-DRAFT",
            dp_ids=[d.id for d in dps] or None,
        )
    return {"kps": kps, "dps": dps, "bindings": bindings}


def dp_exists(dp_id: str) -> bool:
    return get_dp(dp_id) is not None
