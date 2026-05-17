import re

from invoice_dispute_resolution.core.schemas import (
    DecisionRecommendation,
    DraftResponse,
    EvidencePackage,
    VerifierResult,
)


class VerifierAgent:
    internal_id_pattern = re.compile(r"\bev_[A-Za-z0-9_\-]+\b|\bcase_[A-Za-z0-9_\-]+\b")

    def run(
        self,
        decision: DecisionRecommendation,
        draft: DraftResponse,
        evidence: EvidencePackage,
    ) -> VerifierResult:
        issues: list[str] = []
        if not evidence.evidence:
            issues.append("no_evidence_for_response")
        available_ids = {item.evidence_id for item in evidence.evidence}
        if decision.evidence_ids and not set(decision.evidence_ids).issubset(available_ids):
            issues.append("decision_references_unknown_evidence")
        if not draft.customer_visible_citations and decision.action.value != "escalate":
            issues.append("missing_customer_visible_citations")
        internal_leak = bool(self.internal_id_pattern.search(draft.body))
        if internal_leak:
            issues.append("internal_evidence_or_case_id_leaked_to_customer")
        unsupported = 0 if draft.customer_visible_citations or decision.action.value == "escalate" else 1
        if unsupported:
            issues.append("unsupported_customer_claim")
        pii_risk = bool(re.search(r"\b\d{10,}\b", draft.body))
        if pii_risk:
            issues.append("possible_pii_or_long_identifier_in_response")
        return VerifierResult(
            passed=not issues,
            issues=issues,
            grounded_claims=len(draft.customer_visible_citations),
            unsupported_claims=unsupported,
            pii_risk=pii_risk,
            internal_id_leakage=internal_leak,
        )
