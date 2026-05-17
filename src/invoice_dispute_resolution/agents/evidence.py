from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidencePackage
from invoice_dispute_resolution.rag.base import EvidenceRetriever


class EvidenceRetrievalAgent:
    def __init__(self, retriever: EvidenceRetriever) -> None:
        self.retriever = retriever

    def run(self, spec: DisputeSpec, top_k: int = 10) -> EvidencePackage:
        return self.retriever.retrieve(spec, top_k=top_k)
