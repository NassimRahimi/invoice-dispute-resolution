import json
from pathlib import Path

from invoice_dispute_resolution.core.schemas import CaseRecord


class JsonCaseRepository:
    def __init__(self, state_dir: Path | str) -> None:
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)

    def save(self, record: CaseRecord) -> None:
        (self.state_dir / f"{record.case_id}.json").write_text(record.model_dump_json(indent=2), encoding="utf-8")

    def get(self, case_id: str) -> CaseRecord | None:
        path = self.state_dir / f"{case_id}.json"
        if not path.exists():
            return None
        return CaseRecord(**json.loads(path.read_text(encoding="utf-8")))
