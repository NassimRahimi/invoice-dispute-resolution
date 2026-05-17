from typing import Protocol

from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidencePackage


class EvidenceRetriever(Protocol):
    def retrieve(self, spec: DisputeSpec, top_k: int = 10) -> EvidencePackage: ...
