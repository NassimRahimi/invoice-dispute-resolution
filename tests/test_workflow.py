from invoice_dispute_resolution.core.enums import WorkflowState
from invoice_dispute_resolution.core.schemas import CaseInput, HumanApprovalRecord
from invoice_dispute_resolution.workflows.orchestrator import DisputeOrchestrator


def sample_input(amount: float = 150) -> CaseInput:
    return CaseInput(
        customer_text=(
            f"Customer:CUST-001 Invoice:INV-1001 Shipment:SHP-77 Contract:CON-001 "
            f"Charge:DND invoice_date:2026-03-12 amount:{amount} detention charge seems unfair"
        ),
        metadata={"route": "EU-NORTH", "region": "EU", "currency": "USD", "access_tags": ["eu", "billing"]},
    )


def test_case_create_uses_real_case_id_in_first_audit_event() -> None:
    result = DisputeOrchestrator().create_case(sample_input())
    assert result.audit is not None
    assert result.audit.events[0].case_id == result.case_id
    assert result.audit.events[0].case_id != "unknown"


def test_medium_case_requires_hitl_not_execution() -> None:
    result = DisputeOrchestrator().create_case(sample_input(amount=150))
    assert result.state == WorkflowState.HITL_REQUIRED
    assert result.decision is not None
    assert result.decision.required_approval is True


def test_approve_then_execute() -> None:
    orchestrator = DisputeOrchestrator()
    result = orchestrator.create_case(sample_input(amount=150))
    approved = orchestrator.approve_case(
        result.case_id,
        HumanApprovalRecord(
            case_id=result.case_id, approved=True, approver="reviewer@example.com", reason="approved in test"
        ),
    )
    assert approved.state == WorkflowState.READY_TO_EXECUTE
    executed = orchestrator.execute_case(result.case_id)
    assert executed.state == WorkflowState.EXECUTED


def test_missing_invoice_escalates_at_intake() -> None:
    result = DisputeOrchestrator().create_case(CaseInput(customer_text="Customer:CUST-001 amount:10"))
    assert result.state == WorkflowState.ESCALATED
    assert result.dispute_spec is not None
    assert "invoice_id" in result.dispute_spec.missing_fields


def test_low_risk_case_auto_approves_and_executes_without_hitl() -> None:
    orchestrator = DisputeOrchestrator()
    result = orchestrator.create_case(sample_input(amount=50))
    assert result.state == WorkflowState.READY_TO_EXECUTE
    assert result.decision is not None
    assert result.decision.required_approval is False
    assert result.approval is not None
    assert result.approval.approved is True
    assert result.approval.approver == "system:low_risk_auto"
    executed = orchestrator.execute_case(result.case_id)
    assert executed.state == WorkflowState.EXECUTED


def test_execute_transitions_to_failed_when_broker_denies_write() -> None:
    orchestrator = DisputeOrchestrator()
    result = orchestrator.create_case(sample_input(amount=50))
    assert result.state == WorkflowState.READY_TO_EXECUTE
    orchestrator.tool_broker.manifest.tools["crm_note_update"].allowed = False
    failed = orchestrator.execute_case(result.case_id)
    assert failed.state == WorkflowState.FAILED
    assert failed.audit is not None
    event_types = [event.event_type for event in failed.audit.events]
    assert "case_execution_failed" in event_types
