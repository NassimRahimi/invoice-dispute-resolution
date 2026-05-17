from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidencePackage


class EvidenceQualityGate:
    def __init__(self, min_score: float = 0.65) -> None:
        self.min_score = min_score

    def evaluate(self, spec: DisputeSpec, package: EvidencePackage) -> tuple[bool, list[str]]:
        issues: list[str] = []
        if not package.evidence:
            issues.append("no_evidence")
        if package.missing_evidence:
            issues.extend(package.missing_evidence)
        if package.conflicting_evidence:
            issues.extend([f"conflict:{x}" for x in package.conflicting_evidence])
        for item in package.evidence:
            if item.score < self.min_score:
                issues.append(f"low_score:{item.evidence_id}")
            if item.customer_id and spec.customer_id and item.customer_id != spec.customer_id:
                issues.append(f"cross_customer_leakage:{item.evidence_id}")
            if item.contract_id and spec.contract_id and item.contract_id != spec.contract_id:
                issues.append(f"wrong_contract:{item.evidence_id}")
            if spec.invoice_date:
                if item.effective_from and item.effective_from > spec.invoice_date:
                    issues.append(f"wrong_effective_date:{item.evidence_id}")
                if item.effective_to and item.effective_to < spec.invoice_date:
                    issues.append(f"expired_evidence:{item.evidence_id}")
            if not item.citation:
                issues.append(f"missing_citation:{item.evidence_id}")
            if item.stale:
                issues.append(f"stale_evidence:{item.evidence_id}")
        if not package.citations:
            issues.append("citation_coverage_zero")
        return not issues, issues
