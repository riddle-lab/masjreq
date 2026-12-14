"""Pipeline runner with progress events and run history."""

from __future__ import annotations

import json
import time
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from data360.lakehouse.lineage_store import record_medallion_lineage
from data360.lakehouse.models import (
    LayerStats,
    PipelineDefinition,
    PipelineRun,
    ProgressEvent,
    RunTarget,
)
from data360.lakehouse.paths import lake_root
from data360.lakehouse.stages.bronze import run_bronze
from data360.lakehouse.stages.gold import run_gold
from data360.lakehouse.stages.silver import run_silver
from data360.lakehouse.store import DeltaLiteStore

ProgressCb = Callable[[ProgressEvent], None]


def _utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _runs_path() -> Path:
    p = lake_root() / "runs" / "history.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _pipeline_yaml() -> Path:
    return Path(__file__).resolve().parent / "pipelines" / "medallion.yaml"


def load_pipeline_definition() -> PipelineDefinition:
    raw = yaml.safe_load(_pipeline_yaml().read_text(encoding="utf-8"))
    return PipelineDefinition(
        id=raw["id"],
        name=raw["name"],
        description=raw.get("description", ""),
        stages=raw.get("stages", []),
        edges=raw.get("edges", []),
    )


def list_runs(limit: int = 50) -> list[PipelineRun]:
    path = _runs_path()
    if not path.exists():
        return []
    runs: list[PipelineRun] = []
    for line in path.read_text(encoding="utf-8").splitlines()[-limit:]:
        if line.strip():
            runs.append(PipelineRun.model_validate(json.loads(line)))
    return list(reversed(runs))


def get_run(run_id: str) -> PipelineRun | None:
    for run in list_runs(limit=200):
        if run.run_id == run_id:
            return run
    return None


def last_run() -> PipelineRun | None:
    runs = list_runs(limit=1)
    return runs[0] if runs else None


def _persist_run(run: PipelineRun) -> None:
    with _runs_path().open("a", encoding="utf-8") as fh:
        fh.write(run.model_dump_json() + "\n")


def _layer_from_stats(stats: dict[str, Any], status: str = "succeeded") -> LayerStats:
    return LayerStats(
        status=status,  # type: ignore[arg-type]
        tables_written=int(stats.get("tables_written", 0)),
        rows_in=int(stats.get("rows_in", 0)),
        rows_out=int(stats.get("rows_out", 0)),
        quarantined=int(stats.get("quarantined", 0)),
        dq_score=stats.get("dq_score"),
        duration_ms=int(stats.get("duration_ms", 0)),
        message=str(stats.get("message", "")),
    )


def run_pipeline(
    target: RunTarget = "all",
    *,
    emit: ProgressCb | None = None,
    force_fixtures: bool = False,
) -> PipelineRun:
    """Execute medallion stages. Emits progress callbacks for SSE."""
    run_id = str(uuid.uuid4())
    started = _utc_now()
    run = PipelineRun(
        run_id=run_id,
        target=target,
        status="running",
        started_at=started,
        layers={},
    )

    def _emit(event: ProgressEvent) -> None:
        if emit:
            emit(event)

    _emit(
        ProgressEvent(
            run_id=run_id,
            event="run_started",
            message=f"Pipeline target={target}",
            ts=_utc_now(),
            run=run,
        )
    )

    stages: list[tuple[str, str, Any]] = []
    if target in ("bronze", "all"):
        stages.append(
            (
                "bronze",
                "bronze.ingest",
                lambda store: run_bronze(
                    store, run_id=run_id, emit=emit, force_fixtures=force_fixtures
                ),
            )
        )
    if target in ("silver", "all"):
        stages.append(
            (
                "silver",
                "silver.harmonize",
                lambda store: run_silver(store, run_id=run_id, emit=emit),
            )
        )
    if target in ("gold", "all"):
        stages.append(
            ("gold", "gold.publish", lambda store: run_gold(store, run_id=run_id, emit=emit))
        )

    try:
        # Release BI's DuckDB handles so this process can open RW on the same file.
        try:
            from data360.bi.access import reset_bi_store

            reset_bi_store()
        except Exception:
            pass

        with DeltaLiteStore() as store:
            for layer, stage_id, fn in stages:
                _emit(
                    ProgressEvent(
                        run_id=run_id,
                        event="stage_started",
                        stage=stage_id,
                        layer=layer,  # type: ignore[arg-type]
                        message=f"Starting {stage_id}",
                        ts=_utc_now(),
                    )
                )
                t0 = time.perf_counter()
                stats = fn(store)
                stats["duration_ms"] = int((time.perf_counter() - t0) * 1000)
                run.layers[layer] = _layer_from_stats(stats)
                _emit(
                    ProgressEvent(
                        run_id=run_id,
                        event="stage_finished",
                        stage=stage_id,
                        layer=layer,  # type: ignore[arg-type]
                        rows_in=stats.get("rows_in"),
                        rows_out=stats.get("rows_out"),
                        quarantined=stats.get("quarantined"),
                        dq_score=stats.get("dq_score"),
                        message=stats.get("message", ""),
                        ts=_utc_now(),
                    )
                )

        if target == "all":
            record_medallion_lineage(run_id)

        run.status = "succeeded"
        run.finished_at = _utc_now()
        _persist_run(run)
        # Re-attach BI to refreshed gold tables for dashboards.
        try:
            from data360.bi.access import get_bi_store

            get_bi_store().refresh()
        except Exception:
            pass
        _emit(
            ProgressEvent(
                run_id=run_id,
                event="run_finished",
                message="Pipeline succeeded",
                ts=_utc_now(),
                run=run,
            )
        )
        return run
    except Exception as exc:
        run.status = "failed"
        run.finished_at = _utc_now()
        run.error = str(exc)
        _persist_run(run)
        _emit(
            ProgressEvent(
                run_id=run_id,
                event="error",
                message=str(exc),
                ts=_utc_now(),
                run=run,
            )
        )
        raise


def iter_pipeline(
    target: RunTarget = "all",
    *,
    force_fixtures: bool = False,
) -> Iterator[ProgressEvent]:
    """Generator that yields progress events then completes the run."""
    queue: list[ProgressEvent] = []

    def emit(event: ProgressEvent) -> None:
        queue.append(event)

    # Run synchronously but drain events as they arrive via callback —
    # we collect then yield; for true streaming the API uses a queue thread.
    # Here we yield after the fact for CLI; API uses threaded queue.
    run_pipeline(target, emit=emit, force_fixtures=force_fixtures)
    yield from queue
