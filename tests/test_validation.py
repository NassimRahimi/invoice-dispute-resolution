from datetime import date

from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidencePackage
from invoice_dispute_resolution.core.validation import validate_business_rules


def test_missing_trusted_facts_fail_closed() -> None:
    spec = DisputeSpec(invoice_id="I1", charge_code="DND", invoice_date=date(2026, 1, 1), disputed_amount=10)
    result = validate_business_rules(
        spec, EvidencePackage(case_id=spec.case_id, evidence=[], trusted_facts={}, evidence_hash="empty")
    )
    assert result.passed is False
    assert result.invoice_exists is False
    assert "invoice_missing_or_unconfirmed" in result.issues
