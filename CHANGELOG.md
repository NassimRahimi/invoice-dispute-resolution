# Changelog

## 0.2.1

### Fixed
- Subpackages now have `__init__.py` files so `pip install -e .` works without `PYTHONPATH=src`.
- `execute_case` wraps tool broker calls in `try/except`; a denial transitions the case to `FAILED` with an audit event instead of crashing mid-write.
- Low-risk decisions record a `system:low_risk_auto` `HumanApprovalRecord` at create time so per-tool `requires_approval` is the single, traceable gate (the previous workflow-level bypass is removed).
- `idr sample` now loads the bundled sample case via `importlib.resources` and works from any working directory.
- Removed orphan `IDR_AUTO_EXECUTE_LOW_RISK` from `.env.example` and `Settings`.

### Added
- `IDR_API_TOKEN` setting. When set, `POST /cases/{id}/execute` requires `Authorization: Bearer <token>`; returns 401 on missing, 403 on mismatch.
- End-to-end API test covering create → approve → execute → audit, plus token-required, token-missing, token-wrong, token-correct cases.
- Tests for low-risk auto-approval path and broker-denial-during-execute `FAILED` transition.
- Dockerfile runs as non-root user (`uid 1000`).
- Kubernetes deployment manifest includes pod and container `securityContext` (`runAsNonRoot`, `readOnlyRootFilesystem`, drop ALL capabilities, `RuntimeDefault` seccomp), `emptyDir` volumes for the writable audit/state paths, and CPU/memory requests and limits.
