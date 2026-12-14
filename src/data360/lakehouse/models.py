"""Lakehouse run, table, and quality models (API + runner contracts)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

LayerName = Literal["bronze", "silver", "gold", "quarantine"]
RunTarget = Literal["bronze", "silver", "gold", "all"]
RunStatus = Literal["queued", "running", "succeeded", "failed"]


class LayerStats(BaseModel):
    status: RunStatus = "queued"
    tables_written: int = 0
    rows_in: int = 0
    rows_out: int = 0
    quarantined: int = 0
    dq_score: float | None = None
    duration_ms: int = 0
    message: str = ""


class PipelineRun(BaseModel):
    run_id: str
    target: RunTarget
    status: RunStatus
    started_at: str
    finished_at: str | None = None
    layers: dict[str, LayerStats] = Field(default_factory=dict)
    error: str | None = None


class ProgressEvent(BaseModel):
    """SSE / streaming progress payload."""

    run_id: str
    event: Literal[
        "run_started",
        "stage_started",
        "stage_progress",
        "stage_finished",
        "dq_result",
        "run_finished",
        "error",
    ]
    stage: str | None = None
    layer: LayerName | None = None
    table: str | None = None
    rows_in: int | None = None
    rows_out: int | None = None
    quarantined: int | None = None
    dq_score: float | None = None
    message: str = ""
    ts: str
    run: PipelineRun | None = None


class TableInfo(BaseModel):
    name: str
    layer: LayerName
    version: int
    row_count: int
    columns: list[str] = Field(default_factory=list)
    path: str = ""
    source_system: str | None = None
    updated_at: str | None = None
    dq_score: float | None = None


class TablePreview(BaseModel):
    name: str
    layer: LayerName
    version: int
    columns: list[str]
    rows: list[dict[str, Any]]


class QuarantineRow(BaseModel):
    table: str
    layer: str
    rule_id: str
    reason: str
    dimension: str
    row_payload: dict[str, Any] = Field(default_factory=dict)
    run_id: str
    quarantined_at: str


class DqRuleResult(BaseModel):
    rule_id: str
    name: str
    dimension: str
    table: str
    layer: str
    passed: int
    failed: int
    score: float
    message: str = ""


class DqScorecard(BaseModel):
    as_of: str
    overall_score: float
    by_dimension: dict[str, float] = Field(default_factory=dict)
    by_layer: dict[str, float] = Field(default_factory=dict)
    rules: list[DqRuleResult] = Field(default_factory=list)
    quarantine_counts: dict[str, int] = Field(default_factory=dict)
    trend: list[dict[str, Any]] = Field(default_factory=list)


class LakehouseStatus(BaseModel):
    status: str = "ready"
    workstream: str = "lakehouse"
    ready: bool = True
    layers: dict[str, dict[str, Any]] = Field(default_factory=dict)
    last_run: PipelineRun | None = None
    duckdb_path: str = ""
    lake_root: str = ""


class PipelineDefinition(BaseModel):
    id: str
    name: str
    description: str = ""
    stages: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, str]] = Field(default_factory=list)


class LineageGraph(BaseModel):
    nodes: list[dict[str, Any]] = Field(default_factory=list)
    edges: list[dict[str, Any]] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
