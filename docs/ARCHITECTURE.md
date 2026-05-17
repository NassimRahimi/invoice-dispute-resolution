# Architecture

This package implements a controlled case-processing workflow for invoice disputes.

## Target flow

```text
RECEIVED
→ NORMALISED
→ EVIDENCE_RETRIEVED
→ PRICING_VALIDATED
→ DECISION_RECOMMENDED
→ VERIFIED
→ HITL_REQUIRED or READY_TO_EXECUTE
→ EXECUTED or CLOSED
```

## Runtime contracts

- `CaseInput`
- `DisputeSpec`
- `EvidenceItem`
- `EvidencePackage`
- `ValidationResult`
- `DecisionRecommendation`
- `DraftResponse`
- `VerifierResult`
- `HumanApprovalRecord`
- `ToolCallRequest`
- `ToolCallResult`
- `AuditEvent`
- `CaseRecord`

## Control rules

- No free-running agents.
- No agent calls enterprise systems directly.
- No decision without evidence.
- No tool call without authorization.
- No customer response without verifier pass.
- No write-back without policy approval.
- Missing deterministic facts fail closed.
- High risk, conflicting evidence, missing evidence, or policy exception escalates.

## Retrieval design

Retrieval is a workflow, not one search call:

1. Build `DisputeSpec`.
2. Build metadata filters: customer, contract, region, route, effective date, access tags.
3. Retrieve candidates.
4. Rerank.
5. Validate evidence quality.
6. Create immutable `EvidencePackage`.
7. Pass only approved evidence to decision flow.

Structured financial facts are not RAGed. Invoice amount, balance, FX, tax, charge-code math, and pricing calculations must come from deterministic tools or governed tables.

## Production adapters

The local implementation is intentionally adapter-based. Replace:

- `InMemoryEvidenceRetriever` with `AzureSearchEvidenceRetriever`.
- `InMemoryCaseRepository` with Cosmos DB/SQL/Postgres.
- local tool handlers with CRM, ERP, billing, shipment, pricing, contract, and approval APIs.
- synchronous orchestrator with durable workflow engine.
- JSONL audit with immutable audit and SIEM pipeline.
