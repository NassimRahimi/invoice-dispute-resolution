from fastapi.testclient import TestClient

from invoice_dispute_resolution.api.app import create_app
from invoice_dispute_resolution.core.config import Settings
from invoice_dispute_resolution.observability.audit import AuditLogger
from invoice_dispute_resolution.repositories.in_memory import InMemoryCaseRepository
from invoice_dispute_resolution.workflows.orchestrator import DisputeOrchestrator


def _client(tmp_path, api_token: str | None = None) -> TestClient:
    settings = Settings(
        audit_dir=tmp_path / "audit",
        state_dir=tmp_path / "state",
        api_token=api_token,
    )
    audit = AuditLogger(settings.audit_dir)
    orchestrator = DisputeOrchestrator(settings=settings, repository=InMemoryCaseRepository(), audit=audit)
    return TestClient(create_app(orchestrator))


def _case_payload(amount: float = 150) -> dict:
    return {
        "channel": "email",
        "customer_text": (
            f"Customer:CUST-001 Invoice:INV-1001 Shipment:SHP-77 Contract:CON-001 "
            f"Charge:DND invoice_date:2026-03-12 amount:{amount} detention charge seems unfair"
        ),
        "metadata": {"route": "EU-NORTH", "region": "EU", "currency": "USD", "access_tags": ["eu", "billing"]},
    }


def _create_and_approve(client: TestClient) -> str:
    create = client.post("/cases", json=_case_payload(amount=150))
    assert create.status_code == 200
    case_id = create.json()["case_id"]
    approve = client.post(
        f"/cases/{case_id}/approve",
        json={"case_id": case_id, "approved": True, "approver": "reviewer@example.com", "reason": "test approval"},
    )
    assert approve.status_code == 200
    return case_id


def test_health(tmp_path) -> None:
    assert _client(tmp_path).get("/health").json() == {"status": "ok"}


def test_full_hitl_path_create_approve_execute_audit(tmp_path) -> None:
    client = _client(tmp_path)
    case_id = _create_and_approve(client)
    execute = client.post(f"/cases/{case_id}/execute")
    assert execute.status_code == 200
    assert execute.json()["state"] == "EXECUTED"
    audit = client.get(f"/cases/{case_id}/audit")
    assert audit.status_code == 200
    event_types = [event["event_type"] for event in audit.json()["events"]]
    for required in [
        "case_received",
        "dispute_spec_created",
        "evidence_package_created",
        "business_validation_completed",
        "decision_recommended",
        "verifier_completed",
        "hitl_required",
        "human_approval_recorded",
        "case_executed",
    ]:
        assert required in event_types, f"missing audit event: {required}"


def test_missing_required_intake_fields_returns_escalated(tmp_path) -> None:
    client = _client(tmp_path)
    response = client.post(
        "/cases",
        json={"channel": "email", "customer_text": "Customer:CUST-001 amount:10", "metadata": {}},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "ESCALATED"
    assert "invoice_id" in body["dispute_spec"]["missing_fields"]


def test_execute_is_open_when_no_token_configured(tmp_path) -> None:
    client = _client(tmp_path, api_token=None)
    case_id = _create_and_approve(client)
    response = client.post(f"/cases/{case_id}/execute")
    assert response.status_code == 200


def test_execute_returns_401_when_token_required_and_missing(tmp_path) -> None:
    client = _client(tmp_path, api_token="s3cret")
    case_id = _create_and_approve(client)
    response = client.post(f"/cases/{case_id}/execute")
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


def test_execute_returns_403_when_token_is_wrong(tmp_path) -> None:
    client = _client(tmp_path, api_token="s3cret")
    case_id = _create_and_approve(client)
    response = client.post(
        f"/cases/{case_id}/execute",
        headers={"Authorization": "Bearer wrong"},
    )
    assert response.status_code == 403


def test_execute_succeeds_with_correct_token(tmp_path) -> None:
    client = _client(tmp_path, api_token="s3cret")
    case_id = _create_and_approve(client)
    response = client.post(
        f"/cases/{case_id}/execute",
        headers={"Authorization": "Bearer s3cret"},
    )
    assert response.status_code == 200
    assert response.json()["state"] == "EXECUTED"
