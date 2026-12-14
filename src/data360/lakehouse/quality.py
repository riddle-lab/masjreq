"""Data quality rules, quarantine, and scorecards."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from data360.domain.ids import DEMO_AS_OF
from data360.lakehouse.models import DqRuleResult, DqScorecard, QuarantineRow
from data360.lakehouse.paths import lake_root
from data360.lakehouse.store import DeltaLiteStore


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class DqRule:
    rule_id: str
    name: str
    dimension: str
    table: str
    layer: str
    check: Callable[[list[dict[str, Any]]], tuple[list[dict[str, Any]], list[dict[str, Any]], str]]


def _completeness(field: str) -> Callable[[list[dict[str, Any]]], tuple[list, list, str]]:
    def _run(rows: list[dict[str, Any]]) -> tuple[list, list, str]:
        good, bad = [], []
        for r in rows:
            val = r.get(field)
            if val is None or str(val).strip() == "":
                bad.append({**r, "_dq_reason": f"missing {field}"})
            else:
                good.append(r)
        return good, bad, f"completeness of {field}"

    return _run


def _uniqueness(field: str) -> Callable[[list[dict[str, Any]]], tuple[list, list, str]]:
    def _run(rows: list[dict[str, Any]]) -> tuple[list, list, str]:
        seen: set[str] = set()
        good, bad = [], []
        for r in rows:
            key = str(r.get(field, ""))
            if key in seen:
                bad.append({**r, "_dq_reason": f"duplicate {field}={key}"})
            else:
                seen.add(key)
                good.append(r)
        return good, bad, f"uniqueness of {field}"

    return _run


def _validity_in(
    field: str, allowed: set[str]
) -> Callable[[list[dict[str, Any]]], tuple[list, list, str]]:
    def _run(rows: list[dict[str, Any]]) -> tuple[list, list, str]:
        good, bad = [], []
        for r in rows:
            val = str(r.get(field, "")).strip()
            if val and val not in allowed:
                bad.append({**r, "_dq_reason": f"invalid {field}={val}"})
            else:
                good.append(r)
        return good, bad, f"validity of {field}"

    return _run


def _referential(
    field: str, valid_ids: set[str]
) -> Callable[[list[dict[str, Any]]], tuple[list, list, str]]:
    def _run(rows: list[dict[str, Any]]) -> tuple[list, list, str]:
        good, bad = [], []
        for r in rows:
            val = str(r.get(field, "")).strip()
            if val and val not in valid_ids:
                bad.append({**r, "_dq_reason": f"orphan {field}={val}"})
            else:
                good.append(r)
        return good, bad, f"referential {field}"

    return _run


SILVER_DQ_RULES: list[DqRule] = [
    DqRule(
        "DQ-SIL-CPTY-001",
        "Counterparty golden_id present",
        "completeness",
        "counterparty_golden",
        "silver",
        _completeness("golden_id"),
    ),
    DqRule(
        "DQ-SIL-CPTY-002",
        "Counterparty golden_id unique",
        "uniqueness",
        "counterparty_golden",
        "silver",
        _uniqueness("golden_id"),
    ),
    DqRule(
        "DQ-SIL-TRD-001",
        "Trade booking_key unique after dedupe",
        "uniqueness",
        "trades_harmonized",
        "silver",
        _uniqueness("booking_key"),
    ),
    DqRule(
        "DQ-SIL-TRD-002",
        "Trade ccy pair validity",
        "validity",
        "trades_harmonized",
        "silver",
        _validity_in(
            "pair",
            {"USD/AED", "EUR/USD", "GBP/USD", "USD/INR", "USD/SAR", ""},
        ),
    ),
    DqRule(
        "DQ-SIL-CSA-001",
        "CSA threshold completeness",
        "completeness",
        "collateral_csa",
        "silver",
        _completeness("threshold_aed"),
    ),
    DqRule(
        "DQ-SIL-HQLA-001",
        "HQLA encumbrance flag present",
        "completeness",
        "securities_hqla",
        "silver",
        _completeness("encumbered"),
    ),
    DqRule(
        "DQ-SIL-APP-001",
        "Application employment completeness",
        "completeness",
        "credit_applications",
        "silver",
        _completeness("employment"),
    ),
]


class QualityService:
    def __init__(self, store: DeltaLiteStore) -> None:
        self.store = store
        self._history_path = lake_root() / "quarantine" / "_dq_history.json"
        self._results_path = lake_root() / "quarantine" / "_dq_last_results.json"
        self._last_results: list[DqRuleResult] = []
        self._last_quarantine: list[QuarantineRow] = []
        self._load_last_results()

    def _load_history(self) -> list[dict[str, Any]]:
        if not self._history_path.exists():
            return []
        return json.loads(self._history_path.read_text(encoding="utf-8"))

    def _save_history(self, entry: dict[str, Any]) -> None:
        hist = self._load_history()
        hist.append(entry)
        self._history_path.parent.mkdir(parents=True, exist_ok=True)
        self._history_path.write_text(json.dumps(hist[-30:], indent=2), encoding="utf-8")

    def _load_last_results(self) -> None:
        if not self._results_path.exists():
            return
        raw = json.loads(self._results_path.read_text(encoding="utf-8"))
        self._last_results = [DqRuleResult.model_validate(r) for r in raw.get("rules", [])]
        self._last_quarantine = [QuarantineRow.model_validate(r) for r in raw.get("quarantine", [])]

    def _save_last_results(self) -> None:
        self._results_path.parent.mkdir(parents=True, exist_ok=True)
        self._results_path.write_text(
            json.dumps(
                {
                    "rules": [r.model_dump() for r in self._last_results],
                    "quarantine": [q.model_dump() for q in self._last_quarantine],
                },
                indent=2,
                default=str,
            ),
            encoding="utf-8",
        )

    def evaluate_silver(self, run_id: str) -> tuple[list[DqRuleResult], list[QuarantineRow], float]:
        results: list[DqRuleResult] = []
        quarantine: list[QuarantineRow] = []
        for rule in SILVER_DQ_RULES:
            rows = self.store.read_rows(rule.layer, rule.table)
            if not rows:
                results.append(
                    DqRuleResult(
                        rule_id=rule.rule_id,
                        name=rule.name,
                        dimension=rule.dimension,
                        table=rule.table,
                        layer=rule.layer,
                        passed=0,
                        failed=0,
                        score=1.0,
                        message="no rows",
                    )
                )
                continue
            good, bad, msg = rule.check(rows)
            total = len(good) + len(bad)
            score = (len(good) / total) if total else 1.0
            results.append(
                DqRuleResult(
                    rule_id=rule.rule_id,
                    name=rule.name,
                    dimension=rule.dimension,
                    table=rule.table,
                    layer=rule.layer,
                    passed=len(good),
                    failed=len(bad),
                    score=round(score, 4),
                    message=msg,
                )
            )
            for row in bad:
                reason = str(row.pop("_dq_reason", msg))
                quarantine.append(
                    QuarantineRow(
                        table=rule.table,
                        layer=rule.layer,
                        rule_id=rule.rule_id,
                        reason=reason,
                        dimension=rule.dimension,
                        row_payload={k: v for k, v in row.items() if not str(k).startswith("_")},
                        run_id=run_id,
                        quarantined_at=_utc_now(),
                    )
                )

        # Persist quarantine table
        q_rows = [q.model_dump() for q in quarantine]
        # Flatten row_payload for parquet friendliness
        flat = []
        for q in q_rows:
            payload = q.pop("row_payload", {})
            flat.append({**q, "row_json": json.dumps(payload, default=str)})
        self.store.write_table("quarantine", "silver_rejects", flat, mode="overwrite")

        overall = round(sum(r.score for r in results) / len(results), 4) if results else 1.0
        self._last_results = results
        self._last_quarantine = quarantine
        self._save_last_results()
        self._save_history(
            {
                "as_of": DEMO_AS_OF,
                "run_id": run_id,
                "overall_score": overall,
                "quarantined": len(quarantine),
                "ts": _utc_now(),
                "by_dimension": self._by_dimension(results),
            }
        )
        return results, quarantine, overall

    @staticmethod
    def _by_dimension(results: list[DqRuleResult]) -> dict[str, float]:
        buckets: dict[str, list[float]] = {}
        for r in results:
            buckets.setdefault(r.dimension, []).append(r.score)
        return {k: round(sum(v) / len(v), 4) for k, v in buckets.items()}

    def scorecard(self) -> DqScorecard:
        results = self._last_results
        if not results:
            # Attempt reload from last quarantine meta
            hist = self._load_history()
            if hist:
                last = hist[-1]
                return DqScorecard(
                    as_of=last.get("as_of", DEMO_AS_OF),
                    overall_score=float(last.get("overall_score", 0)),
                    by_dimension=last.get("by_dimension", {}),
                    quarantine_counts={"silver_rejects": int(last.get("quarantined", 0))},
                    trend=[
                        {
                            "ts": h.get("ts"),
                            "overall_score": h.get("overall_score"),
                            "quarantined": h.get("quarantined"),
                        }
                        for h in hist[-10:]
                    ],
                )
            return DqScorecard(as_of=DEMO_AS_OF, overall_score=0.0)

        by_layer: dict[str, list[float]] = {}
        for r in results:
            by_layer.setdefault(r.layer, []).append(r.score)
        hist = self._load_history()
        q_counts: dict[str, int] = {}
        for q in self._last_quarantine:
            q_counts[q.table] = q_counts.get(q.table, 0) + 1
        return DqScorecard(
            as_of=DEMO_AS_OF,
            overall_score=round(sum(r.score for r in results) / len(results), 4),
            by_dimension=self._by_dimension(results),
            by_layer={k: round(sum(v) / len(v), 4) for k, v in by_layer.items()},
            rules=results,
            quarantine_counts=q_counts,
            trend=[
                {
                    "ts": h.get("ts"),
                    "overall_score": h.get("overall_score"),
                    "quarantined": h.get("quarantined"),
                }
                for h in hist[-10:]
            ],
        )

    def list_quarantine(self, limit: int = 100) -> list[dict[str, Any]]:
        rows = self.store.read_rows("quarantine", "silver_rejects", limit=limit)
        out = []
        for r in rows:
            payload = {}
            if r.get("row_json"):
                try:
                    payload = json.loads(str(r["row_json"]))
                except json.JSONDecodeError:
                    payload = {"raw": r.get("row_json")}
            out.append({**r, "row_payload": payload})
        return out

    def rule_catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "rule_id": r.rule_id,
                "name": r.name,
                "dimension": r.dimension,
                "table": r.table,
                "layer": r.layer,
            }
            for r in SILVER_DQ_RULES
        ]
