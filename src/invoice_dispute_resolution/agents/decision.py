from invoice_dispute_resolution.core.enums import DecisionAction
from invoice_dispute_resolution.core.policy import RiskPolicy
from invoice_dispute_resolution.core.schemas import (
    DecisionRecommendation,
    DisputeSpec,
    EvidencePackage,
    ValidationResult,
)


class DecisionRiskAgent:
    def __init__(self, policy: RiskPolicy | None = None) -> None:
        self.policy = policy or RiskPolicy()

    def run(self, spec: DisputeSpec, evidence: EvidencePackage, validation: ValidationResult) -> DecisionRecommendation:
        risk_tier, reasons = self.policy.decide_risk(spec, evidence, validation)
        if not validation.passed:
            action = DecisionAction.ESCALATE
            confidence = 0.2
            rationale = "Business validation failed; the case requires human review."
        elif spec.disputed_amount is not None and spec.disputed_amount <= 100:
            action = DecisionAction.GOODWILL_WAIVER
            confidence = 0.82
            rationale = "Low-value dispute with cited contract, tariff, and policy evidence."
        else:
            action = DecisionAction.PARTIAL_ADJUSTMENT
            confidence = 0.72
            rationale = "Evidence supports a customer-impacting adjustment recommendation that requires approval."
        recommendation = DecisionRecommendation(
            action=action,
            risk_tier=risk_tier,
            confidence=confidence,
            rationale=rationale,
            required_approval=False,
            policy_reasons=reasons,
            evidence_ids=[item.evidence_id for item in evidence.evidence],
        )
        recommendation.required_approval = self.policy.requires_approval(recommendation)
        return recommendation
