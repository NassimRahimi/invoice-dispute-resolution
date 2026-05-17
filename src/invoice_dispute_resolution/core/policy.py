from invoice_dispute_resolution.core.config import Settings, get_settings
from invoice_dispute_resolution.core.enums import DecisionAction, RiskTier
from invoice_dispute_resolution.core.schemas import (
    DecisionRecommendation,
    DisputeSpec,
    EvidencePackage,
    ValidationResult,
)


class RiskPolicy:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()

    def decide_risk(
        self, spec: DisputeSpec, evidence: EvidencePackage, validation: ValidationResult
    ) -> tuple[RiskTier, list[str]]:
        reasons: list[str] = []
        amount = spec.disputed_amount or 0.0
        if amount > 1000:
            reasons.append("financial_exposure_high")
        if evidence.missing_evidence:
            reasons.append("missing_evidence")
        if evidence.conflicting_evidence:
            reasons.append("conflicting_evidence")
        if not validation.passed:
            reasons.append("business_validation_failed")
        if "strategic_customer" in spec.access_tags:
            reasons.append("strategic_customer")
        if "legal_sensitive" in spec.access_tags:
            reasons.append("legal_sensitive")

        if any(
            r in reasons
            for r in [
                "financial_exposure_high",
                "conflicting_evidence",
                "legal_sensitive",
                "business_validation_failed",
            ]
        ):
            return RiskTier.HIGH, reasons
        if reasons or amount > self.settings.max_financial_auto_approval:
            if amount > self.settings.max_financial_auto_approval:
                reasons.append("amount_above_auto_approval")
            return RiskTier.MEDIUM, reasons
        return RiskTier.LOW, reasons

    def requires_approval(self, recommendation: DecisionRecommendation) -> bool:
        if recommendation.action == DecisionAction.ESCALATE:
            return True
        if recommendation.risk_tier == RiskTier.HIGH:
            return True
        if recommendation.risk_tier == RiskTier.MEDIUM and self.settings.require_hitl_for_medium:
            return True
        return False
