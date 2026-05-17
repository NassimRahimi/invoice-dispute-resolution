from typing import Protocol


class ModelGateway(Protocol):
    def complete_json(self, prompt_version: str, payload: dict) -> dict: ...


class LocalRuleBasedGateway:
    """Placeholder with the same boundary as a governed model gateway."""

    def complete_json(self, prompt_version: str, payload: dict) -> dict:
        return {"prompt_version": prompt_version, "payload": payload, "mode": "local_rule_based"}
