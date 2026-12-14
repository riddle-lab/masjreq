"""Runtime: classify → select context → retrieve KP/DP → query → evaluate → answer."""

from __future__ import annotations

import uuid

from data360.config.settings import get_settings
from data360.contexts.authz import is_authorized
from data360.contexts.runtime.audit import write_audit
from data360.contexts.runtime.evaluators import (
    EVALUATORS,
    evaluate_ops_quarantine,
    is_hero_shaped,
    is_ops_question,
)
from data360.contexts.runtime.intent_classifier import classify
from data360.contexts.runtime.llm import complete_followup
from data360.contexts.store import get_context_store
from data360.domain.chat import ChatAnswer, ChatRequest, ShowYourWork
from data360.domain.ids import USE_CASE_CONTEXT, UseCaseId


def ask(request: ChatRequest) -> ChatAnswer:
    settings = get_settings()
    store = get_context_store()

    # Operational DQ/quarantine questions bypass use-case hero evaluators.
    if is_ops_question(request.question) and not request.use_case_id:
        result = evaluate_ops_quarantine(request.question)
        ctx_id = str(result.get("context_id") or USE_CASE_CONTEXT[UseCaseId.CPTY_LIMIT])
        intent_id = str(result.get("intent_id") or "INT-OPS-DQ-STATUS")
        lineage_run_id = f"LIN-{uuid.uuid4().hex[:10].upper()}"
        audit_id = write_audit(
            {
                "action": "chat_answer",
                "context_id": ctx_id,
                "intent_id": intent_id,
                "persona": request.persona,
                "question": request.question,
                "decision": result.get("decision"),
                "path": "ops_runtime",
                "lineage_run_id": lineage_run_id,
                "metrics": [m.model_dump() for m in result.get("metrics", [])],
            }
        )
        show = ShowYourWork(
            context_id=ctx_id,
            intent_id=intent_id,
            kp_ids=list(result.get("kp_ids", [])),
            dp_ids=list(result.get("dp_ids", [])),
            bindings=list(result.get("bindings", [])),
            query_description=str(result.get("query_description", "")),
            lineage=[str(x) for x in result.get("lineage", [])],
            audit_id=audit_id,
            as_of=str(result.get("as_of") or settings.demo_as_of),
            approval_required=False,
        )
        return ChatAnswer(
            decision=result.get("decision"),
            summary=result["summary"],
            context_id=ctx_id,
            intent_id=intent_id,
            kp_ids=list(result.get("kp_ids", [])),
            dp_ids=list(result.get("dp_ids", [])),
            metrics=list(result.get("metrics", [])),
            evidence=list(result.get("evidence", [])),
            bi=list(result.get("bi", [])),
            show_your_work=show,
            lineage_run_id=lineage_run_id,
            audit_id=audit_id,
            status="ok",
            detail={"path": "ops_runtime", "hybrid": "bi+context"},
        )

    classified = classify(
        request.question,
        use_case_id=request.use_case_id,
        context_id=request.context_id,
    )

    ctx = store.get(classified.context_id)
    if ctx is None:
        return ChatAnswer(
            decision=None,
            summary=f"Published context {classified.context_id} was not found.",
            status="error",
        )

    if ctx.status not in {"published", "review_required"}:
        return ChatAnswer(
            decision=None,
            summary=f"Context {ctx.id} is not published (status={ctx.status}).",
            context_id=ctx.id,
            status="error",
        )

    allowed, reason = is_authorized(
        ctx,
        request.persona,
        enforce=settings.auth_enforce,
        action="consume",
    )
    if not allowed:
        return ChatAnswer(
            decision=None,
            summary=f"Not authorized to consume context {ctx.id}: {reason}",
            context_id=ctx.id,
            status="forbidden",
            detail={"authz_reason": reason, "note": "Membership is not authorization"},
        )

    evaluator = EVALUATORS[classified.use_case_id]
    if is_hero_shaped(request.question, classified.use_case_id) or request.use_case_id:
        result = evaluator(request.question)
    else:
        # Free-form follow-up: still run evaluator when keywords soft-match, else LLM path
        if classified.confidence in {"high", "medium"}:
            result = evaluator(request.question)
        else:
            context_summary = (
                f"Using {ctx.name} ({ctx.id} v{ctx.version}). "
                f"Intents: {', '.join(i.name for i in ctx.intents)}. "
                "Deterministic path available for hero scenarios."
            )
            summary, llm_meta = complete_followup(
                request.question,
                context_summary,
                context_id=ctx.id,
            )
            audit_id = write_audit(
                {
                    "action": "chat_answer",
                    "context_id": ctx.id,
                    "intent_id": classified.intent_id,
                    "persona": request.persona,
                    "question": request.question,
                    "decision": None,
                    "path": "llm_followup",
                    "llm": llm_meta,
                }
            )
            return ChatAnswer(
                decision=None,
                summary=summary,
                context_id=ctx.id,
                intent_id=classified.intent_id,
                kp_ids=[r.id for r in ctx.kp_refs],
                dp_ids=[r.id for r in ctx.dp_refs],
                audit_id=audit_id,
                status="ok",
                show_your_work=ShowYourWork(
                    context_id=ctx.id,
                    intent_id=classified.intent_id,
                    kp_ids=[r.id for r in ctx.kp_refs],
                    dp_ids=[r.id for r in ctx.dp_refs],
                    bindings=[b.id for b in ctx.bindings],
                    query_description="No gold query — free-form follow-up via private LLM seam",
                    lineage=[],
                    audit_id=audit_id,
                    as_of=settings.demo_as_of,
                    approval_required=False,
                ),
                detail={
                    "classification": classified.rationale,
                    "llm": llm_meta,
                    "simulated": True,
                },
            )

    lineage_run_id = f"LIN-{uuid.uuid4().hex[:10].upper()}"
    audit_id = write_audit(
        {
            "action": "chat_answer",
            "context_id": ctx.id,
            "intent_id": classified.intent_id,
            "persona": request.persona,
            "question": request.question,
            "decision": result.get("decision"),
            "use_case_id": classified.use_case_id.value,
            "lineage_run_id": lineage_run_id,
            "path": "governed_runtime",
            "metrics": [m.model_dump() for m in result.get("metrics", [])],
        }
    )

    show = ShowYourWork(
        context_id=ctx.id,
        intent_id=classified.intent_id,
        kp_ids=list(result.get("kp_ids", [])),
        dp_ids=list(result.get("dp_ids", [])),
        bindings=list(result.get("bindings", [])),
        query_description=str(result.get("query_description", "")),
        lineage=[str(x) for x in result.get("lineage", [])],
        audit_id=audit_id,
        as_of=str(result.get("as_of") or settings.demo_as_of),
        approval_required=bool(result.get("approval_required")),
        approval_reason=result.get("approval_reason"),
    )

    return ChatAnswer(
        decision=result.get("decision"),
        summary=result["summary"],
        context_id=ctx.id,
        intent_id=classified.intent_id,
        kp_ids=list(result.get("kp_ids", [])),
        dp_ids=list(result.get("dp_ids", [])),
        metrics=list(result.get("metrics", [])),
        evidence=list(result.get("evidence", [])),
        bi=list(result.get("bi", [])),
        show_your_work=show,
        lineage_run_id=lineage_run_id,
        audit_id=audit_id,
        status="ok",
        detail={
            "classification": classified.rationale,
            "classification_confidence": classified.confidence,
            "context_version": ctx.version,
            "authz": reason,
            "impact_flag": ctx.impact_flag,
        },
    )
