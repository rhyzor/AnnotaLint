from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from annotalint.models import Guideline, Label, Spec


class SpecLoadError(ValueError):
    """Raised when a AnnotaLint YAML file is invalid or malformed."""


def _string(value: Any, field: str, *, required: bool = True) -> str:
    if value is None and not required:
        return ""
    if not isinstance(value, str):
        raise SpecLoadError(f"'{field}' must be a string")
    value = value.strip()
    if required and not value:
        raise SpecLoadError(f"'{field}' must not be empty")
    return value


def _string_list(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list):
        raise SpecLoadError(f"'{field}' must be a list of strings")
    result: list[str] = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise SpecLoadError(f"'{field}[{index}]' must be a non-empty string")
        result.append(item.strip())
    return tuple(result)


def parse_spec_data(data: Any) -> Spec:
    if not isinstance(data, dict):
        raise SpecLoadError("The YAML document must contain a mapping at its root")

    version = data.get("version", 1)
    if version != 1 and version != "1":
        raise SpecLoadError(f"Unsupported spec version {version!r}; supported version is 1")

    name = _string(data.get("name", "Untitled annotation spec"), "name")
    task = _string(data.get("task", "classification"), "task")

    raw_labels = data.get("labels")
    if not isinstance(raw_labels, list):
        raise SpecLoadError("'labels' must be a list")

    labels: list[Label] = []
    for index, raw in enumerate(raw_labels):
        where = f"labels[{index}]"
        if not isinstance(raw, dict):
            raise SpecLoadError(f"'{where}' must be a mapping")
        label_name = _string(raw.get("name"), f"{where}.name")
        description = _string(raw.get("description", ""), f"{where}.description", required=False)
        examples = _string_list(raw.get("examples", []), f"{where}.examples")
        labels.append(Label(name=label_name, description=description, examples=examples))

    raw_guidelines = data.get("guidelines", [])
    if not isinstance(raw_guidelines, list):
        raise SpecLoadError("'guidelines' must be a list")

    guidelines: list[Guideline] = []
    for index, raw in enumerate(raw_guidelines):
        where = f"guidelines[{index}]"
        if not isinstance(raw, dict):
            raise SpecLoadError(f"'{where}' must be a mapping")
        guideline_id = _string(raw.get("id"), f"{where}.id")
        text = _string(raw.get("text", ""), f"{where}.text", required=False)
        applies_to = _string_list(raw.get("applies_to", []), f"{where}.applies_to")
        excludes = _string_list(raw.get("excludes", []), f"{where}.excludes")
        guidelines.append(Guideline(
            id=guideline_id,
            text=text,
            applies_to=applies_to,
            excludes=excludes,
        ))

    return Spec(name=name, task=task, labels=tuple(labels), guidelines=tuple(guidelines))


def load_spec(path: str | Path) -> Spec:
    spec_path = Path(path)
    try:
        raw_text = spec_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SpecLoadError(f"Cannot read spec file '{spec_path}': {exc}") from exc

    try:
        data = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        raise SpecLoadError(f"Invalid YAML in '{spec_path}': {exc}") from exc

    return parse_spec_data(data)
