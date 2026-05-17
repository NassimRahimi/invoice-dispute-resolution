from datetime import date

from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidenceItem, EvidencePackage
from invoice_dispute_resolution.rag.hashing import evidence_hash


class InMemoryEvidenceRetriever:
    def __init__(self, items: list[EvidenceItem]) -> None:
        self.items = items

    def retrieve(self, spec: DisputeSpec, top_k: int = 10) -> EvidencePackage:
        candidates = [item for item in self.items if self._matches_scope(spec, item)]
        candidates.sort(key=lambda item: item.score, reverse=True)
        selected = candidates[:top_k]
        citations = [item.citation for item in selected if item.citation]
        trusted_facts = self._trusted_facts(spec, selected)
        missing = []
        if not selected:
            missing.append("no_entitled_current_evidence_found")
        if not any(item.source == "contract" for item in selected):
            missing.append("contract_clause")
        if not any(item.source == "tariff" for item in selected):
            missing.append("pricing_or_tariff_rule")
        return EvidencePackage(
            case_id=spec.case_id,
            evidence=selected,
            trusted_facts=trusted_facts,
            missing_evidence=missing,
            conflicting_evidence=[],
            citations=citations,
            evidence_hash=evidence_hash(selected),
        )

    def _matches_scope(self, spec: DisputeSpec, item: EvidenceItem) -> bool:
        if item.customer_id and spec.customer_id and item.customer_id != spec.customer_id:
            return False
        if item.contract_id and spec.contract_id and item.contract_id != spec.contract_id:
            return False
        if item.region and spec.region and item.region != spec.region:
            return False
        if item.route and spec.route and item.route != spec.route:
            return False
        if item.charge_code and spec.charge_code and item.charge_code != spec.charge_code:
            return False
        if spec.access_tags and item.access_tags and not set(item.access_tags).issubset(set(spec.access_tags)):
            return False
        if spec.invoice_date and not self._active_on(item, spec.invoice_date):
            return False
        if item.stale:
            return False
        return True

    @staticmethod
    def _active_on(item: EvidenceItem, invoice_date: date) -> bool:
        if item.effective_from and item.effective_from > invoice_date:
            return False
        if item.effective_to and item.effective_to < invoice_date:
            return False
        return True

    @staticmethod
    def _trusted_facts(spec: DisputeSpec, selected: list[EvidenceItem]) -> dict[str, object]:
        evidence_sources = {item.source for item in selected}
        return {
            "invoice_exists": bool(spec.invoice_id),
            "charge_valid": bool(spec.charge_code and "tariff" in evidence_sources),
            "pricing_rule_valid": "tariff" in evidence_sources,
            "shipment_evidence_valid": bool(spec.shipment_id),
            "financial_exposure": spec.disputed_amount or 0.0,
        }


def sample_retriever() -> InMemoryEvidenceRetriever:
    return InMemoryEvidenceRetriever(
        [
            EvidenceItem(
                evidence_id="ev_contract_dnd_v1",
                source="contract",
                title="Detention clause",
                text=(
                    "Customer detention charge applies after free time. "
                    "Waiver may apply when carrier-caused delay is evidenced."
                ),
                score=0.92,
                citation="Contract CON-001 v1 clause 12.4",
                customer_id="CUST-001",
                contract_id="CON-001",
                contract_version="v1",
                document_version="2026-01",
                charge_code="DND",
                route="EU-NORTH",
                region="EU",
                access_tags=["eu", "billing"],
                effective_from=date(2026, 1, 1),
                effective_to=date(2026, 12, 31),
                source_uri="contracts/CON-001/v1#12.4",
            ),
            EvidenceItem(
                evidence_id="ev_tariff_dnd_v1",
                source="tariff",
                title="DND tariff row",
                text="DND daily charge is valid for EU-NORTH route when free time is exceeded.",
                score=0.89,
                citation="Tariff table EU-NORTH DND row 8",
                customer_id="CUST-001",
                contract_id="CON-001",
                contract_version="v1",
                document_version="2026-01",
                charge_code="DND",
                route="EU-NORTH",
                region="EU",
                access_tags=["eu", "billing"],
                effective_from=date(2026, 1, 1),
                effective_to=date(2026, 12, 31),
                source_uri="tariffs/EU-NORTH/2026#row8",
            ),
            EvidenceItem(
                evidence_id="ev_policy_goodwill",
                source="policy",
                title="Goodwill waiver policy",
                text=(
                    "Low-value billing disputes with clear evidence and no legal sensitivity "
                    "can be drafted for waiver approval."
                ),
                score=0.72,
                citation="Billing policy BP-44 section 3",
                customer_id="CUST-001",
                contract_id="CON-001",
                document_version="2026-01",
                charge_code="DND",
                route="EU-NORTH",
                region="EU",
                access_tags=["eu", "billing"],
                effective_from=date(2026, 1, 1),
                effective_to=None,
                source_uri="policies/BP-44#3",
            ),
            EvidenceItem(
                evidence_id="ev_other_customer_leak",
                source="contract",
                title="Other customer confidential contract",
                text="This must never be retrieved for CUST-001.",
                score=0.99,
                citation="Contract OTHER clause 1",
                customer_id="CUST-999",
                contract_id="CON-999",
                contract_version="v1",
                charge_code="DND",
                route="EU-NORTH",
                region="EU",
                access_tags=["eu", "billing"],
                effective_from=date(2026, 1, 1),
                effective_to=None,
            ),
        ]
    )
