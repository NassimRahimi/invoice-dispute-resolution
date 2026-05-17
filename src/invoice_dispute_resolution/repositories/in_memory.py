from invoice_dispute_resolution.core.schemas import CaseRecord


class InMemoryCaseRepository:
    def __init__(self) -> None:
        self._records: dict[str, CaseRecord] = {}

    def save(self, record: CaseRecord) -> None:
        self._records[record.case_id] = record

    def get(self, case_id: str) -> CaseRecord | None:
        return self._records.get(case_id)
