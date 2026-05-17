import json
from pathlib import Path
from typing import Any

from invoice_dispute_resolution.core.enums import WorkflowState
from invoice_dispute_resolution.core.schemas import AuditEvent, AuditTrace


class AuditLogger:
    def __init__(self, audit_dir: Path | str | None = None) -> None:
        self.audit_dir = Path(audit_dir or ".audit")
        self.audit_dir.mkdir(parents=True, exist_ok=True)
        self._events: dict[str, list[AuditEvent]] = {}

    def log(
        self,
        case_id: str,
        state: WorkflowState,
        event_type: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            case_id=case_id,
            state=state,
            event_type=event_type,
            message=message,
            payload=payload or {},
        )
        self._events.setdefault(case_id, []).append(event)
        with (self.audit_dir / f"{case_id}.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(event.model_dump_json() + "\n")
        return event

    def trace(self, case_id: str, final_state: WorkflowState) -> AuditTrace:
        events = list(self._events.get(case_id, []))
        path = self.audit_dir / f"{case_id}.jsonl"
        if not events and path.exists():
            events = [
                AuditEvent(**json.loads(line)) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
            ]
        return AuditTrace(case_id=case_id, final_state=final_state, events=events)
