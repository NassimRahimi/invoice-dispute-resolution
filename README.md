# Invoice Dispute Resolution

[![CI](https://github.com/NassimRahimi/invoice-dispute-resolution/actions/workflows/ci.yml/badge.svg)](https://github.com/NassimRahimi/invoice-dispute-resolution/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Reference Python package for a controlled invoice dispute workflow: collect evidence, validate it deterministically, route risk to a human when needed, keep an audit trail. Not a chatbot, not a production billing or ERP system — an implementation pattern that can be extended into real enterprise systems.

Status: local reference implementation with tests, API, CLI, Docker, and GitHub Actions CI.

---

## What it demonstrates

Typed contracts, evidence-first decisioning, deterministic validation, default-deny tool access, human approval, and audit trail.

The implementation uses FastAPI, Typer, Pydantic, local repositories, local retrieval, tests, Docker, and CI. No LLM is required to run the sample.

---

## Workflow

```text
Customer dispute
→ DisputeSpec
→ EvidencePackage
→ ValidationResult
→ DecisionRecommendation
→ VerifierResult
→ Human approval or execution
→ AuditTrace
```

Decisions depend on verified evidence, business validation, tool outputs, risk policy, and human approval where required. The model is not the source of truth.

---

## Project structure

```text
src/invoice_dispute_resolution/
  agents/          bounded workflow steps
  api/             FastAPI app
  core/            schemas, settings, validation logic
  observability/   audit and metrics
  rag/             evidence retrieval interfaces and local retriever
  repositories/    case storage interfaces
  tools/           tool broker and tool manifest
  workflows/       orchestrator

config/            policy and tool configuration
data/sample/       sample dispute case and evidence
infra/             Docker and Kubernetes starter files
.github/workflows/ CI
tests/             unit and workflow tests
```

---

## Quick start

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .[dev]

make quality      # ruff + mypy + pytest
idr sample        # run the bundled sample case end to end
idr run "Customer:CUST-001 Invoice:INV-1001 Contract:CON-001 Charge:DND invoice_date:2026-03-12 amount:150 detention dispute"
```

Run the API:

```bash
make run-api
curl http://localhost:8080/health
curl -X POST http://localhost:8080/cases \
  -H "content-type: application/json" \
  -d @data/sample/case.json
```

---

## API

```text
POST /cases                   create and process a case
GET  /cases/{case_id}          read case state
POST /cases/{case_id}/approve  record human approval
POST /cases/{case_id}/execute  execute approved action
GET  /cases/{case_id}/audit    read audit trail
GET  /metrics                  read basic counters
GET  /health                   health check
```

---

## Configuration

Common environment variables:

```text
IDR_ENV=local
IDR_AUDIT_DIR=.audit
IDR_STATE_DIR=.local_state
IDR_API_TOKEN=
```

`IDR_API_TOKEN` guards `POST /cases/{id}/execute`. When set, requests must present `Authorization: Bearer <token>`; missing token returns 401, wrong token returns 403. When unset, the endpoint is open (local development only). This is a demo guard, not a production security model.

---

## Safety defaults

- No free-running agents; agents never call enterprise systems directly.
- All tool access goes through a broker; write tools require approval.
- Missing evidence fails closed; medium and high-risk routes to human review.
- Customer responses are verified before execution.
- State changes and tool calls are audited.

---

## Local implementation

| Area               | Current implementation       |
| ------------------ | ---------------------------- |
| Evidence retrieval | In-memory retriever          |
| Case storage       | In-memory / local repository |
| Agents             | Rule-based workflow steps    |
| Audit              | Local audit log              |
| API                | FastAPI                      |
| CLI                | Typer                        |
| Validation         | Deterministic Python checks  |

---

## Enterprise extension points

| Local component       | Possible enterprise replacement                                |
| --------------------- | -------------------------------------------------------------- |
| In-memory retriever   | Azure AI Search or equivalent                                  |
| Rule-based agents     | LLM-assisted agents behind the same schemas                      |
| Local case repository | SQL, Postgres, Cosmos DB, or workflow state store              |
| Local tool handlers   | CRM, ERP, billing, shipment, pricing, contract APIs            |
| Local audit           | Immutable storage, SIEM, data lake, or audit logs          |
| Synchronous workflow  | Temporal, Azure Durable Functions, Dapr Workflow               |
| Simple API token      | OIDC / SSO / workload identity                                 |

---

## What this is not

- A deployed invoice dispute platform.
- A billing, CRM, or ERP system.
- A production security model.
- A claim of real customer deployment.

Production use would require real identity, durable orchestration, real system integrations, immutable audit, monitoring, data governance, security hardening, runbooks, and operational ownership.

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md).

## License

See [LICENSE](LICENSE).
