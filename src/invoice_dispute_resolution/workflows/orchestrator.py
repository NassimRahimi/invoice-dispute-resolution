from invoice_dispute_resolution.agents.decision import DecisionRiskAgent
from invoice_dispute_resolution.agents.evidence import EvidenceRetrievalAgent
from invoice_dispute_resolution.agents.intake import IntakeClassificationAgent
from invoice_dispute_resolution.agents.response import ResponseDraftingAgent
from invoice_dispute_resolution.agents.verifier import VerifierAgent
from invoice_dispute_resolution.core.config import Settings, get_settings
from invoice_dispute_resolution.core.enums import ToolKind, WorkflowState
from invoice_dispute_resolution.core.schemas import (
    CaseInput,
    CaseRecord,
    HumanApprovalRecord,
    ToolCallRequest,
    WorkflowResult,
)
from invoice_dispute_resolution.core.validation import validate_business_rules
from invoice_dispute_resolution.observability.audit import AuditLogger
from invoice_dispute_resolution.observability.metrics import metrics
from invoice_dispute_resolution.rag.base import EvidenceRetriever
from invoice_dispute_resolution.rag.in_memory import sample_retriever
from invoice_dispute_resolution.rag.quality import EvidenceQualityGate
from invoice_dispute_resolution.repositories.case_repository import CaseRepository
from invoice_dispute_resolution.repositories.in_memory import InMemoryCaseRepository
from invoice_dispute_resolution.tools.broker import ToolAuthorizationError, ToolBroker


class DisputeOrchestrator:
    def __init__(
        self,
        settings: Settings | None = None,
        retriever: EvidenceRetriever | None = None,
        repository: CaseRepository | None = None,
        audit: AuditLogger | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.audit = audit or AuditLogger(self.settings.audit_dir)
        self.repository = repository or InMemoryCaseRepository()
        self.retriever = retriever or sample_retriever()
        self.intake = IntakeClassificationAgent()
        self.evidence_agent = EvidenceRetrievalAgent(self.retriever)
        self.evidence_gate = EvidenceQualityGate(self.settings.retrieval_min_score)
        self.decision_agent = DecisionRiskAgent()
        self.response_agent = ResponseDraftingAgent()
        self.verifier_agent = VerifierAgent()
        self.tool_broker = ToolBroker(self.audit)

    def create_case(self, case_input: CaseInput) -> WorkflowResult:
        metrics.inc("cases_received")
        spec = self.intake.run(case_input)
        self.audit.log(spec.case_id, WorkflowState.RECEIVED, "case_received", "Case received", case_input.model_dump())
        self.audit.log(
            spec.case_id, WorkflowState.NORMALISED, "dispute_spec_created", "DisputeSpec created", spec.model_dump()
        )

        if spec.missing_fields:
            result = WorkflowResult(
                case_id=spec.case_id,
                state=WorkflowState.ESCALATED,
                case_input=case_input,
                dispute_spec=spec,
            )
            self.audit.log(
                spec.case_id,
                WorkflowState.ESCALATED,
                "missing_fields",
                "Required intake fields are missing",
                {"missing_fields": spec.missing_fields},
            )
            return self._save_with_audit(result)

        evidence = self.evidence_agent.run(spec)
        ok, issues = self.evidence_gate.evaluate(spec, evidence)
        if not ok and self.settings.max_repair_attempts > 0:
            self.audit.log(
                spec.case_id,
                WorkflowState.EVIDENCE_RETRIEVED,
                "retrieval_repair_attempt",
                "One bounded evidence repair attempt",
                {"issues": issues},
            )
            evidence = self.evidence_agent.run(spec, top_k=15)
            ok, issues = self.evidence_gate.evaluate(spec, evidence)
        if not ok:
            evidence.missing_evidence = sorted(set(evidence.missing_evidence + issues))
        self.audit.log(
            spec.case_id,
            WorkflowState.EVIDENCE_RETRIEVED,
            "evidence_package_created",
            "EvidencePackage created",
            evidence.model_dump(),
        )

        validation = validate_business_rules(spec, evidence)
        self.audit.log(
            spec.case_id,
            WorkflowState.PRICING_VALIDATED,
            "business_validation_completed",
            "Business validation completed",
            validation.model_dump(),
        )

        decision = self.decision_agent.run(spec, evidence, validation)
        self.audit.log(
            spec.case_id,
            WorkflowState.DECISION_RECOMMENDED,
            "decision_recommended",
            "Decision recommendation created",
            decision.model_dump(),
        )

        draft = self.response_agent.run(decision, evidence)
        verifier = self.verifier_agent.run(decision, draft, evidence)
        verified_state = WorkflowState.VERIFIED if verifier.passed else WorkflowState.ESCALATED
        self.audit.log(spec.case_id, verified_state, "verifier_completed", "Verifier completed", verifier.model_dump())

        if not verifier.passed:
            state = WorkflowState.ESCALATED
            metrics.inc("cases_escalated")
        elif decision.required_approval:
            state = WorkflowState.HITL_REQUIRED
            metrics.inc("cases_hitl_required")
            self.audit.log(spec.case_id, state, "hitl_required", "Human approval required", decision.model_dump())
        else:
            state = WorkflowState.READY_TO_EXECUTE
            metrics.inc("cases_ready_to_execute")
            system_approval = HumanApprovalRecord(
                case_id=spec.case_id,
                approved=True,
                approver="system:low_risk_auto",
                reason="decision.required_approval is False; risk tier within auto-approval policy",
            )
            self.audit.log(
                spec.case_id,
                state,
                "system_approval_recorded",
                "Auto-approval recorded for low-risk decision",
                system_approval.model_dump(),
            )

        approval_for_record = (
            system_approval if state == WorkflowState.READY_TO_EXECUTE and not decision.required_approval else None
        )

        result = WorkflowResult(
            case_id=spec.case_id,
            state=state,
            case_input=case_input,
            dispute_spec=spec,
            evidence_package=evidence,
            validation=validation,
            decision=decision,
            draft_response=draft,
            verifier=verifier,
            approval=approval_for_record,
        )
        return self._save_with_audit(result)

    def approve_case(self, case_id: str, approval: HumanApprovalRecord) -> WorkflowResult:
        record = self._require_case(case_id)
        if approval.case_id != case_id:
            raise ValueError("approval.case_id must match path case_id")
        record.approval = approval
        record.state = WorkflowState.READY_TO_EXECUTE if approval.approved else WorkflowState.CLOSED
        self.audit.log(
            case_id, record.state, "human_approval_recorded", "Human approval recorded", approval.model_dump()
        )
        return self._save_with_audit(WorkflowResult(**record.model_dump()))

    def execute_case(self, case_id: str) -> WorkflowResult:
        record = self._require_case(case_id)
        if record.decision is None or record.draft_response is None:
            raise ValueError("case has no decision or draft response")
        if record.verifier is None or not record.verifier.passed:
            raise PermissionError("verifier must pass before execution")
        if record.approval is None or not record.approval.approved:
            raise PermissionError("approved HumanApprovalRecord is required before execution")
        try:
            for tool_name, payload in [
                ("customer_response_draft", {"body": record.draft_response.body}),
                ("crm_note_update", {"note": record.draft_response.body}),
                ("case_status_update", {"status": "resolved_pending_customer"}),
            ]:
                self.tool_broker.call(
                    ToolCallRequest(
                        case_id=case_id,
                        tool_name=tool_name,
                        tool_kind=ToolKind.WRITE,
                        payload=payload,
                        requested_by="orchestrator",
                    ),
                    approved=True,
                )
        except ToolAuthorizationError as exc:
            record.state = WorkflowState.FAILED
            metrics.inc("cases_failed")
            self.audit.log(
                case_id,
                WorkflowState.FAILED,
                "case_execution_failed",
                "Tool broker denied a write during execution",
                {"reason": str(exc)},
            )
            return self._save_with_audit(WorkflowResult(**record.model_dump()))
        record.state = WorkflowState.EXECUTED
        metrics.inc("cases_executed")
        self.audit.log(case_id, WorkflowState.EXECUTED, "case_executed", "Approved write tools executed", {})
        return self._save_with_audit(WorkflowResult(**record.model_dump()))

    def get_case(self, case_id: str) -> CaseRecord | None:
        return self.repository.get(case_id)

    def _require_case(self, case_id: str) -> CaseRecord:
        record = self.repository.get(case_id)
        if record is None:
            raise KeyError(f"case not found: {case_id}")
        return record

    def _save_with_audit(self, result: WorkflowResult) -> WorkflowResult:
        result.audit = self.audit.trace(result.case_id, result.state)
        self.repository.save(CaseRecord(**result.model_dump()))
        return result
