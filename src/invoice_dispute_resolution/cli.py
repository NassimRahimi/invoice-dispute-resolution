import json
from importlib import resources
from pathlib import Path

import typer
from rich import print

from invoice_dispute_resolution.core.schemas import CaseInput
from invoice_dispute_resolution.workflows.orchestrator import DisputeOrchestrator

app = typer.Typer(help="Invoice dispute resolution reference workflow")


@app.command()
def run(text: str, route: str = "EU-NORTH", region: str = "EU") -> None:
    result = DisputeOrchestrator().create_case(
        CaseInput(customer_text=text, metadata={"route": route, "region": region, "access_tags": ["eu", "billing"]})
    )
    print(result.model_dump())


@app.command()
def sample(path: Path | None = None) -> None:
    if path is not None:
        raw = path.read_text(encoding="utf-8")
    else:
        raw = resources.files("invoice_dispute_resolution._resources").joinpath("sample_case.json").read_text(
            encoding="utf-8"
        )
    result = DisputeOrchestrator().create_case(CaseInput(**json.loads(raw)))
    print(result.model_dump())


if __name__ == "__main__":
    app()
