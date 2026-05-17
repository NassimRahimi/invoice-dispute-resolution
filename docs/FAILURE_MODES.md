# Agentic Failure Modes and Runtime Controls

| Failure mode | Runtime control | Where |
|---|---|---|
| Wrong customer evidence | pre-filter, entitlement gate, evidence quality gate | retrieval |
| Wrong contract version | effective-date filter, versioned chunks, release gate | retrieval |
| Missing invoice fact | fail-closed deterministic validation | validation |
| Hallucinated decision | evidence package, citations, verifier | decision/response |
| Tool misuse | default-deny manifest, scoped payload schema | tool broker |
| Unsafe write-back | HITL approval and write policy | execution |
| Infinite repair loop | bounded retry budget | orchestrator |
| Internal IDs leaked to customer | response verifier | verifier |
| Audit gap | audit event per transition, case repository trace | orchestration |
