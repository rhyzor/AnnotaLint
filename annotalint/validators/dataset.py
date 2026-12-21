from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from annotalint.models import DatasetSummary, Diagnostic, Spec
from annotalint.text import normalize_text


class DatasetLoadError(ValueError):
    """Raised when a dataset cannot be read as CSV or JSONL."""


def load_dataset(path: str | Path) -> list[dict[str, Any]]:
    dataset_path = Path(path)
    suffix = dataset_path.suffix.casefold()
    try:
        if suffix == ".csv":
            with dataset_path.open("r", encoding="utf-8-sig", newline="") as handle:
                return [dict(row) for row in csv.DictReader(handle)]
        if suffix in {".jsonl", ".ndjson"}:
            rows: list[dict[str, Any]] = []
            with dataset_path.open("r", encoding="utf-8") as handle:
                for line_number, line in enumerate(handle, start=1):
                    if not line.strip():
                        continue
                    try:
                        value = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise DatasetLoadError(
                            f"Invalid JSON on line {line_number} of '{dataset_path}': {exc.msg}"
                        ) from exc
                    if not isinstance(value, dict):
                        raise DatasetLoadError(
                            f"Line {line_number} of '{dataset_path}' must contain a JSON object"
                        )
                    rows.append(value)
            return rows
    except OSError as exc:
        raise DatasetLoadError(f"Cannot read dataset '{dataset_path}': {exc}") from exc

    raise DatasetLoadError(
        f"Unsupported dataset format '{suffix}'. Use .csv or .jsonl/.ndjson."
    )


def validate_dataset(
    spec: Spec,
    rows: list[dict[str, Any]],
    *,
    path: str,
    text_column: str,
    label_column: str | None,
) -> tuple[DatasetSummary, list[Diagnostic]]:
    diagnostics: list[Diagnostic] = []
    summary = DatasetSummary(path=path, rows=len(rows))
    known_labels = {label.name.casefold(): label.name for label in spec.labels}
    counts: Counter[str] = Counter()
    unknown: Counter[str] = Counter()
    text_assignments: dict[str, set[str]] = defaultdict(set)

    for index, row in enumerate(rows):
        row_location = f"dataset row {index + 1}"
        if text_column not in row:
            diagnostics.append(Diagnostic(
                code="DATA001", severity="error", location=row_location,
                message=f"Text column '{text_column}' was not found.",
                suggestion="Check --text-column and ensure the dataset contains that field.",
            ))
            # Avoid emitting the same missing-column error for every row.
            break
        raw_text = row.get(text_column)
        text = raw_text.strip() if isinstance(raw_text, str) else ""
        if not text:
            summary.empty_text_rows += 1
            diagnostics.append(Diagnostic(
                code="DATA002", severity="warning", location=f"{row_location}.{text_column}",
                message="This row has an empty or non-string text value.",
                suggestion="Remove the row or provide a non-empty text value.",
            ))

        if label_column:
            if label_column not in row:
                diagnostics.append(Diagnostic(
                    code="DATA003", severity="error", location=row_location,
                    message=f"Label column '{label_column}' was not found.",
                    suggestion="Check --label-column and ensure the dataset contains that field.",
                ))
                break
            raw_label = row.get(label_column)
            label_value = str(raw_label).strip() if raw_label is not None else ""
            if not label_value:
                diagnostics.append(Diagnostic(
                    code="DATA004", severity="warning", location=f"{row_location}.{label_column}",
                    message="This row has no label value.",
                    suggestion="Add a valid label or exclude unlabeled rows from this audit.",
                ))
                continue
            canonical = known_labels.get(label_value.casefold())
            if canonical is None:
                unknown[label_value] += 1
                diagnostics.append(Diagnostic(
                    code="DATA005", severity="error", location=f"{row_location}.{label_column}",
                    message=f"Unknown label '{label_value}' is not defined in the spec.",
                    suggestion="Add the label to the spec or correct the dataset value.",
                ))
                continue
            counts[canonical] += 1
            if text:
                text_assignments[normalize_text(text)].add(canonical)

    summary.label_counts = {label.name: counts.get(label.name, 0) for label in spec.labels}
    summary.unknown_labels = dict(unknown)
    summary.unrepresented_labels = [
        label.name for label in spec.labels if label_column and counts.get(label.name, 0) == 0
    ]

    if label_column:
        for label_name in summary.unrepresented_labels:
            diagnostics.append(Diagnostic(
                code="DATA006", severity="warning", location=f"dataset.{label_column}",
                message=f"Label '{label_name}' has no examples in this dataset.",
                suggestion="Check whether the label is needed, or add representative labeled examples.",
            ))
        for normalized_text, assigned_labels in text_assignments.items():
            if normalized_text and len(assigned_labels) > 1:
                summary.conflicting_texts += 1
                labels = ", ".join(sorted(assigned_labels, key=str.casefold))
                diagnostics.append(Diagnostic(
                    code="DATA007", severity="error", location="dataset.*",
                    message=f"The same normalized text is assigned to multiple labels: {labels}.",
                    suggestion="Review the annotation decision or document a valid multi-label policy.",
                ))

    return summary, diagnostics
