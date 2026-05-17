from datetime import date

from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidenceItem
from invoice_dispute_resolution.rag.in_memory import InMemoryEvidenceRetriever, sample_retriever
from invoice_dispute_resolution.rag.quality import EvidenceQualityGate


def test_effective_date_filter_blocks_wrong_contract_version() -> None:
    retriever = InMemoryEvidenceRetriever(
        [
            EvidenceItem(
                evidence_id="old",
                source="contract",
                title="old clause",
                text="valid old detention clause",
                score=0.9,
                citation="old contract",
                customer_id="C1",
                contract_id="K1",
                contract_version="v1",
                effective_from=date(2025, 1, 1),
                effective_to=date(2025, 12, 31),
            ),
            EvidenceItem(
                evidence_id="new",
                source="contract",
                title="new clause",
                text="valid new detention clause",
                score=0.9,
                citation="new contract",
                customer_id="C1",
                contract_id="K1",
                contract_version="v2",
                effective_from=date(2026, 1, 1),
                effective_to=None,
            ),
        ]
    )
    spec = DisputeSpec(
        customer_id="C1",
        invoice_id="I1",
        contract_id="K1",
        invoice_date=date(2025, 6, 1),
        disputed_amount=100,
        reason="detention dispute",
    )
    package = retriever.retrieve(spec)
    assert [e.evidence_id for e in package.evidence] == ["old"]


def test_cross_customer_leakage_is_not_retrieved() -> None:
    spec = DisputeSpec(
        customer_id="CUST-001",
        invoice_id="INV-1001",
        contract_id="CON-001",
        charge_code="DND",
        invoice_date=date(2026, 3, 12),
        disputed_amount=150,
        route="EU-NORTH",
        region="EU",
        access_tags=["eu", "billing"],
    )
    package = sample_retriever().retrieve(spec)
    assert "ev_other_customer_leak" not in [item.evidence_id for item in package.evidence]


def test_quality_gate_blocks_missing_citation() -> None:
    spec = DisputeSpec(
        customer_id="C1", invoice_id="I1", contract_id="K1", invoice_date=date(2026, 1, 1), disputed_amount=100
    )
    item = EvidenceItem(
        evidence_id="e1",
        source="contract",
        title="t",
        text="x",
        customer_id="C1",
        contract_id="K1",
        effective_from=date(2026, 1, 1),
        citation=None,
    )
    package = InMemoryEvidenceRetriever([item]).retrieve(spec)
    ok, issues = EvidenceQualityGate().evaluate(spec, package)
    assert not ok
    assert "missing_citation:e1" in issues
