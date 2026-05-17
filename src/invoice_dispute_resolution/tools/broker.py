from collections.abc import Callable

from invoice_dispute_resolution.core.enums import ToolDecision, WorkflowState
from invoice_dispute_resolution.core.schemas import ToolCallRequest, ToolCallResult
from invoice_dispute_resolution.observability.audit import AuditLogger
from invoice_dispute_resolution.tools.manifest import ToolManifest, default_manifest


class ToolAuthorizationError(RuntimeError):
    pass


class ToolBroker:
    def __init__(self, audit: AuditLogger, manifest: ToolManifest | None = None) -> None:
        self.audit = audit
        self.manifest = manifest or default_manifest()
        self.handlers: dict[str, Callable[[dict], dict]] = {
            "customer_response_draft": lambda payload: {"draft_id": "draft_local", **payload},
            "crm_note_update": lambda payload: {"crm_note_id": "note_local", **payload},
            "billing_adjustment_request": lambda payload: {"billing_request_id": "billreq_local", **payload},
            "case_status_update": lambda payload: {"case_status": payload.get("status")},
            "pricing_validation": lambda payload: {"pricing_rule_valid": True, **payload},
            "risk_score": lambda payload: {"risk_score": 0.2, **payload},
        }

    def call(self, request: ToolCallRequest, approved: bool = False) -> ToolCallResult:
        policy = self.manifest.tools.get(request.tool_name)
        if policy is None or not policy.allowed:
            return self._deny(request, "tool_not_allowlisted")
        if policy.kind != request.tool_kind:
            return self._deny(request, "tool_kind_mismatch")
        if policy.allowed_requesters and request.requested_by not in policy.allowed_requesters:
            return self._deny(request, "requester_not_allowed")
        if policy.requires_approval and not approved:
            return self._deny(request, "approval_required")
        missing = [field for field in policy.required_fields if field not in request.payload]
        if missing:
            return self._deny(request, f"missing_required_fields:{','.join(missing)}")
        handler = self.handlers.get(request.tool_name, lambda payload: {"accepted": True, **payload})
        output = handler(request.payload)
        result = ToolCallResult(
            case_id=request.case_id,
            tool_name=request.tool_name,
            decision=ToolDecision.ALLOWED,
            success=True,
            output=output,
        )
        self.audit.log(
            request.case_id,
            WorkflowState.READY_TO_EXECUTE,
            "tool_call_allowed",
            request.tool_name,
            result.model_dump(),
        )
        return result

    def _deny(self, request: ToolCallRequest, reason: str) -> ToolCallResult:
        result = ToolCallResult(
            case_id=request.case_id,
            tool_name=request.tool_name,
            decision=ToolDecision.DENIED,
            success=False,
            error=reason,
        )
        self.audit.log(
            request.case_id,
            WorkflowState.FAILED,
            "tool_call_denied",
            reason,
            result.model_dump(),
        )
        raise ToolAuthorizationError(reason)
