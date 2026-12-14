"""Portable agent contracts (Workstream F)."""

from pydantic import BaseModel, Field


class ToolDescriptor(BaseModel):
    """MCP-style tool descriptor (bounded — no arbitrary SQL writes or shell)."""

    name: str
    description: str
    input_schema: dict = Field(default_factory=dict)
    read_only: bool = True
    requires_approval: bool = False
    impact: str = "low"  # low | medium | high


class ToolAllowList(BaseModel):
    tools: list[str] = Field(default_factory=list)
    read_only: bool = True
    descriptors: list[ToolDescriptor] = Field(default_factory=list)


class HumanApprovalPolicy(BaseModel):
    required_for: list[str] = Field(default_factory=list)
    approver_roles: list[str] = Field(default_factory=lambda: ["governance_lead", "risk_manager"])


class AgentGuardrails(BaseModel):
    no_sql_writes: bool = True
    no_shell: bool = True
    pii_redaction: bool = True
    data_residency: str = "in_bank_only"
    max_tool_calls: int = 12


class AgentConfig(BaseModel):
    id: str
    name: str
    description: str = ""
    role: str = ""
    model: str = "deterministic-local"
    autonomy_level: str = "assisted"  # supervised | assisted | autonomous
    runtime_hints: list[str] = Field(default_factory=list)
    allow_list: ToolAllowList = Field(default_factory=ToolAllowList)
    context_bindings: list[str] = Field(default_factory=list)
    guardrails: AgentGuardrails = Field(default_factory=AgentGuardrails)
    human_approval: HumanApprovalPolicy = Field(default_factory=HumanApprovalPolicy)
    portable: bool = True
    category: str = "treasury"  # treasury | data_engineering
    simulated: bool = False


class AgentInvokeRequest(BaseModel):
    input: str
    context_id: str | None = None
    dry_run: bool = False
    approve_high_impact: bool = False


class TraceStep(BaseModel):
    step: int
    agent_id: str
    action: str
    detail: str = ""
    tool: str | None = None
    status: str = "ok"
    requires_approval: bool = False
    approved: bool | None = None


class AgentInvokeResult(BaseModel):
    agent_id: str
    status: str
    summary: str
    output: dict = Field(default_factory=dict)
    trace: list[TraceStep] = Field(default_factory=list)
    handoffs: list[str] = Field(default_factory=list)
    audit_id: str | None = None
    pending_approvals: list[str] = Field(default_factory=list)


class AgentExportBundle(BaseModel):
    agent_id: str
    formats: dict[str, dict] = Field(default_factory=dict)
