from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from invoice_dispute_resolution.core.enums import DecisionAction, RiskTier, ToolDecision, ToolKind, WorkflowState


def utc_now() -> datetime:
    return datetime.now(UTC)


class CaseInput(BaseModel):
    channel: str = "email"
    customer_text: str
    attachments: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    received_at: datetime = Field(default_factory=utc_now)


class DisputeSpec(BaseModel):
    case_id: str = Field(default_factory=lambda: f"case_{uuid4().hex[:12]}")
    request_id: str = Field(default_factory=lambda: f"req_{uuid4().hex[:12]}")
    customer_id: str | None = None
    account_id: str | None = None
    invoice_id: str | None = None
    shipment_id: str | None = None
    contract_id: str | None = None
    charge_code: str | None = None
    dispute_type: str = "invoice_dispute"
    invoice_date: date | None = None
    disputed_amount: float | None = None
    currency: str = "USD"
    route: str | None = None
    region: str | None = None
    reason: str = ""
    access_tags: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    raw_text: str = ""

    @field_validator("disputed_amount")
    @classmethod
    def amount_must_be_positive(cls, value: float | None) -> float | None:
        if value is not None and value < 0:
            raise ValueError("disputed_amount must be positive")
        return value


class EvidenceItem(BaseModel):
    evidence_id: str
    source: str
    title: str
    text: str
    score: float = 1.0
    citation: str | None = None
    customer_id: str | None = None
    account_id: str | None = None
    contract_id: str | None = None
    contract_version: str | None = None
    document_version: str | None = None
    invoice_id: str | None = None
    shipment_id: str | None = None
    charge_code: str | None = None
    route: str | None = None
    region: str | None = None
    access_tags: list[str] = Field(default_factory=list)
    effective_from: date | None = None
    effective_to: date | None = None
    source_uri: str | None = None
    stale: bool = False


class EvidencePackage(BaseModel):
    case_id: str
    evidence: list[EvidenceItem] = Field(default_factory=list)
    trusted_facts: dict[str, Any] = Field(default_factory=dict)
    missing_evidence: list[str] = Field(default_factory=list)
    conflicting_evidence: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    retrieval_config_version: str = "local-retrieval-v1"
    index_version: str = "local-blue"
    model_version: str = "rule-based-local"
    evidence_hash: str
    created_at: datetime = Field(default_factory=utc_now)


class ValidationResult(BaseModel):
    passed: bool
    invoice_exists: bool = False
    charge_valid: bool = False
    contract_active: bool = False
    pricing_rule_valid: bool = False
    shipment_evidence_valid: bool = False
    financial_exposure: float = 0.0
    currency: str = "USD"
    issues: list[str] = Field(default_factory=list)


class DecisionRecommendation(BaseModel):
    action: DecisionAction
    risk_tier: RiskTier
    confidence: float
    rationale: str
    required_approval: bool
    policy_reasons: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class DraftResponse(BaseModel):
    subject: str
    body: str
    customer_visible_citations: list[str] = Field(default_factory=list)
    internal_evidence_ids: list[str] = Field(default_factory=list)


class VerifierResult(BaseModel):
    passed: bool
    issues: list[str] = Field(default_factory=list)
    grounded_claims: int = 0
    unsupported_claims: int = 0
    pii_risk: bool = False
    internal_id_leakage: bool = False


class HumanApprovalRecord(BaseModel):
    case_id: str
    approved: bool
    approver: str
    reason: str
    approved_at: datetime = Field(default_factory=utc_now)


class ToolCallRequest(BaseModel):
    case_id: str
    tool_name: str
    tool_kind: ToolKind
    payload: dict[str, Any] = Field(default_factory=dict)
    requested_by: str


class ToolCallResult(BaseModel):
    case_id: str
    tool_name: str
    decision: ToolDecision
    success: bool
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    executed_at: datetime = Field(default_factory=utc_now)


class AuditEvent(BaseModel):
    case_id: str
    state: WorkflowState
    event_type: str
    message: str
    payload: dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=utc_now)


class AuditTrace(BaseModel):
    case_id: str
    final_state: WorkflowState
    events: list[AuditEvent] = Field(default_factory=list)


class CaseRecord(BaseModel):
    case_id: str
    state: WorkflowState
    case_input: CaseInput | None = None
    dispute_spec: DisputeSpec | None = None
    evidence_package: EvidencePackage | None = None
    validation: ValidationResult | None = None
    decision: DecisionRecommendation | None = None
    draft_response: DraftResponse | None = None
    verifier: VerifierResult | None = None
    approval: HumanApprovalRecord | None = None
    audit: AuditTrace | None = None
    updated_at: datetime = Field(default_factory=utc_now)


class WorkflowResult(CaseRecord):
    pass
