from datetime import date

from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidenceItem, EvidencePackage, ValidationResult


def _is_active(item: EvidenceItem, invoice_date: date | None) -> bool:
    if invoice_date is None:
        return False
    if item.effective_from and item.effective_from > invoice_date:
        return False
    if item.effective_to and item.effective_to < invoice_date:
        return False
    return True


def validate_business_rules(spec: DisputeSpec, evidence: EvidencePackage) -> ValidationResult:
    facts = evidence.trusted_facts
    invoice_exists = bool(facts.get("invoice_exists", False))
    charge_valid = bool(facts.get("charge_valid", False))
    pricing_rule_valid = bool(facts.get("pricing_rule_valid", False))
    shipment_evidence_valid = bool(facts.get("shipment_evidence_valid", False))
    financial_exposure = float(facts.get("financial_exposure", spec.disputed_amount or 0.0) or 0.0)

    contract_items = [item for item in evidence.evidence if item.source in {"contract", "tariff", "policy"}]
    contract_active = any(_is_active(item, spec.invoice_date) for item in contract_items)

    issues: list[str] = []
    if not invoice_exists:
        issues.append("invoice_missing_or_unconfirmed")
    if not charge_valid:
        issues.append("charge_code_missing_or_invalid")
    if not contract_active:
        issues.append("no_active_contract_or_policy_evidence_for_invoice_date")
    if not pricing_rule_valid:
        issues.append("pricing_rule_missing_or_invalid")
    if not shipment_evidence_valid:
        issues.append("shipment_evidence_missing_or_unconfirmed")
    if evidence.missing_evidence:
        issues.extend([f"missing_evidence:{x}" for x in evidence.missing_evidence])
    if evidence.conflicting_evidence:
        issues.extend([f"conflicting_evidence:{x}" for x in evidence.conflicting_evidence])

    return ValidationResult(
        passed=not issues,
        invoice_exists=invoice_exists,
        charge_valid=charge_valid,
        contract_active=contract_active,
        pricing_rule_valid=pricing_rule_valid,
        shipment_evidence_valid=shipment_evidence_valid,
        financial_exposure=financial_exposure,
        currency=spec.currency,
        issues=issues,
    )
