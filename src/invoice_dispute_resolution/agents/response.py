from invoice_dispute_resolution.core.enums import DecisionAction
from invoice_dispute_resolution.core.schemas import DecisionRecommendation, DraftResponse, EvidencePackage


class ResponseDraftingAgent:
    def run(self, decision: DecisionRecommendation, evidence: EvidencePackage) -> DraftResponse:
        citations = evidence.citations[:3]
        if decision.action == DecisionAction.ESCALATE:
            body = (
                "Thank you for contacting us about your invoice dispute. "
                "We need an internal review before we can provide a final answer because "
                "the available evidence is incomplete or requires approval."
            )
        else:
            visible_refs = "; ".join(citations) if citations else "the applicable invoice and contract records"
            body = (
                "Thank you for contacting us about your invoice dispute. "
                f"We reviewed the relevant invoice, contract, tariff, and policy evidence: {visible_refs}. "
                f"Our recommended next step is: {decision.action.value.replace('_', ' ')}. "
                "This draft must pass the required approval workflow before any billing or case update is executed."
            )
        return DraftResponse(
            subject="Invoice dispute review",
            body=body,
            customer_visible_citations=citations,
            internal_evidence_ids=decision.evidence_ids,
        )
