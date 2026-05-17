from invoice_dispute_resolution.agents.verifier import VerifierAgent
from invoice_dispute_resolution.core.enums import DecisionAction, RiskTier
from invoice_dispute_resolution.core.schemas import DecisionRecommendation, DraftResponse, EvidenceItem, EvidencePackage


def test_verifier_blocks_internal_evidence_id_leakage() -> None:
    evidence = EvidencePackage(
        case_id="case_1",
        evidence=[
            EvidenceItem(
                evidence_id="ev_contract_1", source="contract", title="t", text="x", citation="Contract clause 1"
            )
        ],
        citations=["Contract clause 1"],
        evidence_hash="hash",
    )
    decision = DecisionRecommendation(
        action=DecisionAction.GOODWILL_WAIVER,
        risk_tier=RiskTier.LOW,
        confidence=0.8,
        rationale="x",
        required_approval=False,
        evidence_ids=["ev_contract_1"],
    )
    draft = DraftResponse(
        subject="s",
        body="Based on ev_contract_1 we recommend a waiver.",
        customer_visible_citations=["Contract clause 1"],
        internal_evidence_ids=["ev_contract_1"],
    )
    result = VerifierAgent().run(decision, draft, evidence)
    assert not result.passed
    assert result.internal_id_leakage is True
