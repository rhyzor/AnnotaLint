from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Label:
    name: str
    description: str
    examples: tuple[str, ...] = ()


@dataclass(frozen=True)
class Guideline:
    id: str
    text: str
    applies_to: tuple[str, ...] = ()
    excludes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Spec:
    name: str
    task: str
    labels: tuple[Label, ...]
    guidelines: tuple[Guideline, ...] = ()


@dataclass(frozen=True)
class Diagnostic:
    code: str
    severity: str
    message: str
    location: str
    suggestion: str


@dataclass
class DatasetSummary:
    path: str
    rows: int = 0
    empty_text_rows: int = 0
    label_counts: dict[str, int] = field(default_factory=dict)
    unknown_labels: dict[str, int] = field(default_factory=dict)
    unrepresented_labels: list[str] = field(default_factory=list)
    conflicting_texts: int = 0


@dataclass
class AuditReport:
    spec_name: str
    diagnostics: list[Diagnostic] = field(default_factory=list)
    dataset: DatasetSummary | None = None

    @property
    def error_count(self) -> int:
        return sum(d.severity == "error" for d in self.diagnostics)

    @property
    def warning_count(self) -> int:
        return sum(d.severity == "warning" for d in self.diagnostics)

    @property
    def info_count(self) -> int:
        return sum(d.severity == "info" for d in self.diagnostics)

    def to_dict(self) -> dict[str, Any]:
        return {
            "spec_name": self.spec_name,
            "summary": {
                "errors": self.error_count,
                "warnings": self.warning_count,
                "info": self.info_count,
                "total": len(self.diagnostics),
            },
            "diagnostics": [asdict(item) for item in self.diagnostics],
            "dataset": asdict(self.dataset) if self.dataset else None,
        }
