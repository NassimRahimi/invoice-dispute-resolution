import pytest

from invoice_dispute_resolution.core.enums import ToolKind
from invoice_dispute_resolution.core.schemas import ToolCallRequest
from invoice_dispute_resolution.observability.audit import AuditLogger
from invoice_dispute_resolution.tools.broker import ToolAuthorizationError, ToolBroker


def test_default_deny_unknown_tool() -> None:
    broker = ToolBroker(AuditLogger())
    with pytest.raises(ToolAuthorizationError):
        broker.call(
            ToolCallRequest(
                case_id="case_x",
                tool_name="erp_direct_access",
                tool_kind=ToolKind.READ,
                payload={},
                requested_by="test",
            )
        )


def test_write_tool_requires_approval() -> None:
    broker = ToolBroker(AuditLogger())
    with pytest.raises(ToolAuthorizationError):
        broker.call(
            ToolCallRequest(
                case_id="case_x",
                tool_name="crm_note_update",
                tool_kind=ToolKind.WRITE,
                payload={"note": "hello"},
                requested_by="test",
            ),
            approved=False,
        )


def test_write_tool_with_approval_succeeds() -> None:
    broker = ToolBroker(AuditLogger())
    result = broker.call(
        ToolCallRequest(
            case_id="case_x",
            tool_name="crm_note_update",
            tool_kind=ToolKind.WRITE,
            payload={"note": "hello"},
            requested_by="test",
        ),
        approved=True,
    )
    assert result.success is True
