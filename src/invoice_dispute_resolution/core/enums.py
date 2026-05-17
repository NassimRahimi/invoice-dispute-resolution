from enum import StrEnum


class WorkflowState(StrEnum):
    RECEIVED = "RECEIVED"
    NORMALISED = "NORMALISED"
    EVIDENCE_RETRIEVED = "EVIDENCE_RETRIEVED"
    PRICING_VALIDATED = "PRICING_VALIDATED"
    DECISION_RECOMMENDED = "DECISION_RECOMMENDED"
    VERIFIED = "VERIFIED"
    HITL_REQUIRED = "HITL_REQUIRED"
    READY_TO_EXECUTE = "READY_TO_EXECUTE"
    EXECUTED = "EXECUTED"
    CLOSED = "CLOSED"
    ESCALATED = "ESCALATED"
    FAILED = "FAILED"


class DecisionAction(StrEnum):
    REJECT = "reject"
    ACCEPT = "accept"
    PARTIAL_ADJUSTMENT = "partial_adjustment"
    GOODWILL_WAIVER = "goodwill_waiver"
    ESCALATE = "escalate"


class RiskTier(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ToolKind(StrEnum):
    READ = "read"
    DECISION = "decision"
    WRITE = "write"


class ToolDecision(StrEnum):
    ALLOWED = "allowed"
    DENIED = "denied"
