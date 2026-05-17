from collections.abc import Callable

from fastapi import Depends, FastAPI, Header, HTTPException, status

from invoice_dispute_resolution.core.config import get_settings
from invoice_dispute_resolution.core.schemas import CaseInput, HumanApprovalRecord, WorkflowResult
from invoice_dispute_resolution.observability.audit import AuditLogger
from invoice_dispute_resolution.observability.metrics import metrics
from invoice_dispute_resolution.repositories.jsonl import JsonCaseRepository
from invoice_dispute_resolution.workflows.orchestrator import DisputeOrchestrator


def _build_token_dependency(expected_token: str | None) -> Callable[[str | None], None]:
    def require_token(authorization: str | None = Header(default=None)) -> None:
        if expected_token is None:
            return
        if authorization is None or not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing bearer token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        presented = authorization.removeprefix("Bearer ").strip()
        if presented != expected_token:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="invalid token")

    return require_token


def create_app(orchestrator: DisputeOrchestrator) -> FastAPI:
    api = FastAPI(title="Invoice Dispute Resolution API", version="0.2.1")
    require_token = _build_token_dependency(orchestrator.settings.api_token)

    @api.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @api.post("/cases", response_model=WorkflowResult)
    def create_case(case_input: CaseInput) -> WorkflowResult:
        return orchestrator.create_case(case_input)

    @api.get("/cases/{case_id}")
    def get_case(case_id: str):
        record = orchestrator.get_case(case_id)
        if record is None:
            raise HTTPException(status_code=404, detail="case not found")
        return record

    @api.post("/cases/{case_id}/approve", response_model=WorkflowResult)
    def approve_case(case_id: str, approval: HumanApprovalRecord) -> WorkflowResult:
        try:
            return orchestrator.approve_case(case_id, approval)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.post(
        "/cases/{case_id}/execute",
        response_model=WorkflowResult,
        dependencies=[Depends(require_token)],
    )
    def execute_case(case_id: str) -> WorkflowResult:
        try:
            return orchestrator.execute_case(case_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @api.get("/cases/{case_id}/audit")
    def get_audit(case_id: str):
        record = orchestrator.get_case(case_id)
        if record is None:
            raise HTTPException(status_code=404, detail="case not found")
        return record.audit

    @api.get("/metrics")
    def get_metrics() -> dict[str, int]:
        return metrics.snapshot()

    return api


_settings = get_settings()
_repository = JsonCaseRepository(_settings.state_dir)
_audit = AuditLogger(_settings.audit_dir)
_orchestrator = DisputeOrchestrator(settings=_settings, repository=_repository, audit=_audit)
app = create_app(_orchestrator)
