import hashlib

from invoice_dispute_resolution.core.schemas import EvidenceItem


def evidence_hash(items: list[EvidenceItem]) -> str:
    parts = []
    for item in sorted(items, key=lambda x: x.evidence_id):
        parts.append(
            "|".join(
                [
                    item.evidence_id,
                    item.contract_version or "",
                    item.document_version or "",
                    item.citation or "",
                    item.source_uri or "",
                ]
            )
        )
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()
