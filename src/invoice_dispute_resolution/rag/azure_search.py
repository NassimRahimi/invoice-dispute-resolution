from invoice_dispute_resolution.core.schemas import DisputeSpec, EvidencePackage
from invoice_dispute_resolution.rag.base import EvidenceRetriever


class AzureSearchEvidenceRetriever(EvidenceRetriever):
    """Adapter skeleton for Azure AI Search.

    Production implementation should:
    - build metadata filters before vector ranking,
    - combine BM25 + vector + semantic reranking,
    - enforce customer/contract/region/access/effective-date filters,
    - return only cited, versioned, entitled evidence,
    - never treat the index as source of truth.
    """

    def __init__(self, endpoint: str, index_name: str) -> None:
        self.endpoint = endpoint
        self.index_name = index_name

    def retrieve(self, spec: DisputeSpec, top_k: int = 10) -> EvidencePackage:
        raise NotImplementedError(
            "Wire this adapter to azure-search-documents in your enterprise environment. "
            "Keep the EvidencePackage contract stable."
        )
