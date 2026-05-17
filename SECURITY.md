# Security

This package is a reference implementation. Before production use, add:

- Enterprise authentication and authorization.
- Workload identity for cloud resources.
- Secret management through a vault.
- Private networking and egress controls.
- PII redaction and data retention controls.
- Tenant, customer, contract, region, and legal-entity isolation.
- Immutable audit storage.
- SIEM integration.
- Threat-model review for prompt injection, data leakage, tool misuse, and unsafe write-back.

Security-relevant defaults already included:

- Default-deny tool broker.
- Write tools require approval.
- Retrieval pre-filters customer, contract, region, date, and access tags before ranking.
- Missing deterministic facts fail closed.
- Verifier blocks unsupported claims and internal evidence IDs in customer responses.
