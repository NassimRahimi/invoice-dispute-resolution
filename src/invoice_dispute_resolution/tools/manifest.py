from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

from invoice_dispute_resolution.core.enums import ToolKind


class ToolPolicy(BaseModel):
    name: str
    kind: ToolKind
    allowed: bool = False
    requires_approval: bool = False
    allowed_requesters: list[str] = Field(default_factory=list)
    required_fields: list[str] = Field(default_factory=list)


class ToolManifest(BaseModel):
    tools: dict[str, ToolPolicy]

    @classmethod
    def from_yaml(cls, path: Path | str) -> "ToolManifest":
        raw: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        return cls(tools={item["name"]: ToolPolicy(**item) for item in raw.get("tools", [])})


def default_manifest() -> ToolManifest:
    policies = [
        ToolPolicy(
            name="crm_case_lookup",
            kind=ToolKind.READ,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="invoice_lookup",
            kind=ToolKind.READ,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="shipment_lookup",
            kind=ToolKind.READ,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="contract_lookup",
            kind=ToolKind.READ,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="pricing_validation",
            kind=ToolKind.DECISION,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="risk_score",
            kind=ToolKind.DECISION,
            allowed=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="customer_response_draft",
            kind=ToolKind.WRITE,
            allowed=True,
            requires_approval=True,
            allowed_requesters=["orchestrator", "test"],
            required_fields=["body"],
        ),
        ToolPolicy(
            name="crm_note_update",
            kind=ToolKind.WRITE,
            allowed=True,
            requires_approval=True,
            allowed_requesters=["orchestrator", "test"],
            required_fields=["note"],
        ),
        ToolPolicy(
            name="billing_adjustment_request",
            kind=ToolKind.WRITE,
            allowed=True,
            requires_approval=True,
            allowed_requesters=["orchestrator", "test"],
        ),
        ToolPolicy(
            name="case_status_update",
            kind=ToolKind.WRITE,
            allowed=True,
            requires_approval=True,
            allowed_requesters=["orchestrator", "test"],
            required_fields=["status"],
        ),
    ]
    return ToolManifest(tools={policy.name: policy for policy in policies})
