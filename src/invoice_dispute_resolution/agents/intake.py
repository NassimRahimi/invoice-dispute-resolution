import re
from datetime import date
from typing import Any

from invoice_dispute_resolution.core.schemas import CaseInput, DisputeSpec


class IntakeClassificationAgent:
    patterns = {
        "customer_id": r"Customer:([A-Za-z0-9_-]+)",
        "invoice_id": r"Invoice:([A-Za-z0-9_-]+)",
        "shipment_id": r"Shipment:([A-Za-z0-9_-]+)",
        "contract_id": r"Contract:([A-Za-z0-9_-]+)",
        "charge_code": r"Charge:([A-Za-z0-9_-]+)",
        "invoice_date": r"invoice_date:(\d{4}-\d{2}-\d{2})",
        "amount": r"amount:([0-9]+(?:\.[0-9]+)?)",
    }

    def run(self, case_input: CaseInput) -> DisputeSpec:
        text = case_input.customer_text
        values: dict[str, str] = {}
        for field, pattern in self.patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                values[field] = match.group(1)
        invoice_date = date.fromisoformat(values["invoice_date"]) if "invoice_date" in values else None
        metadata: dict[str, Any] = case_input.metadata
        spec = DisputeSpec(
            customer_id=values.get("customer_id"),
            invoice_id=values.get("invoice_id"),
            shipment_id=values.get("shipment_id"),
            contract_id=values.get("contract_id"),
            charge_code=values.get("charge_code"),
            invoice_date=invoice_date,
            disputed_amount=float(values["amount"]) if "amount" in values else None,
            route=str(metadata["route"]) if metadata.get("route") is not None else None,
            region=str(metadata["region"]) if metadata.get("region") is not None else None,
            currency=str(metadata.get("currency", "USD")),
            access_tags=[str(tag) for tag in metadata.get("access_tags", ["eu", "billing"])],
            raw_text=text,
            reason=text,
        )
        required = ["customer_id", "invoice_id", "contract_id", "charge_code", "invoice_date", "disputed_amount"]
        spec.missing_fields = [field for field in required if getattr(spec, field) in (None, "")]
        return spec
