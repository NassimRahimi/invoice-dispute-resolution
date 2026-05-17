from typing import Protocol

from invoice_dispute_resolution.core.schemas import CaseRecord


class CaseRepository(Protocol):
    def save(self, record: CaseRecord) -> None: ...
    def get(self, case_id: str) -> CaseRecord | None: ...
