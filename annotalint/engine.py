from __future__ import annotations

from pathlib import Path

from annotalint.loader import load_spec
from annotalint.models import AuditReport
from annotalint.validators.dataset import load_dataset, validate_dataset
from annotalint.validators.spec import validate_spec


def audit(
    spec_path: str | Path,
    *,
    dataset_path: str | Path | None = None,
    text_column: str = "text",
    label_column: str | None = "label",
) -> AuditReport:
    spec = load_spec(spec_path)
    report = AuditReport(spec_name=spec.name)
    report.diagnostics.extend(validate_spec(spec))

    if dataset_path is not None:
        rows = load_dataset(dataset_path)
        summary, diagnostics = validate_dataset(
            spec,
            rows,
            path=str(dataset_path),
            text_column=text_column,
            label_column=label_column,
        )
        report.dataset = summary
        report.diagnostics.extend(diagnostics)

    return report
