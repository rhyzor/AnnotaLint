from __future__ import annotations

from collections import defaultdict

from annotalint.models import Diagnostic, Spec
from annotalint.text import jaccard_similarity, normalize_text, tokens


# Intentionally conservative: report likely overlap, never claim semantic proof.
_OVERLAP_THRESHOLD = 0.45
_MIN_SHARED_TERMS = 3


def validate_spec(spec: Spec) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []

    if not spec.labels:
        diagnostics.append(Diagnostic(
            code="SPEC001", severity="error", location="labels",
            message="The spec does not define any labels.",
            suggestion="Add at least two labels with names and clear descriptions.",
        ))

    names: dict[str, int] = {}
    for index, label in enumerate(spec.labels):
        normalized_name = label.name.casefold()
        if normalized_name in names:
            diagnostics.append(Diagnostic(
                code="SPEC002", severity="error", location=f"labels[{index}].name",
                message=f"Label name '{label.name}' is duplicated (case-insensitive).",
                suggestion="Give each label a unique name so dataset values map unambiguously.",
            ))
        else:
            names[normalized_name] = index

        if not label.description:
            diagnostics.append(Diagnostic(
                code="SPEC003", severity="warning", location=f"labels[{index}].description",
                message=f"Label '{label.name}' has no description.",
                suggestion="Describe what belongs in this label and, where useful, what does not.",
            ))

        if not label.examples:
            diagnostics.append(Diagnostic(
                code="SPEC004", severity="warning", location=f"labels[{index}].examples",
                message=f"Label '{label.name}' has no examples.",
                suggestion="Add representative examples, including difficult boundary cases.",
            ))

    # Detect exact or normalized duplicates assigned to different labels.
    example_owners: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for label_index, label in enumerate(spec.labels):
        for example_index, example in enumerate(label.examples):
            key = normalize_text(example)
            if key:
                example_owners[key].append((label.name, example_index))

    for normalized, owners in example_owners.items():
        distinct_labels = sorted({owner[0] for owner in owners}, key=str.casefold)
        if len(distinct_labels) > 1:
            locations = ", ".join(f"'{name}'" for name in distinct_labels)
            diagnostics.append(Diagnostic(
                code="SPEC005", severity="error", location="labels.*.examples",
                message=f"The same example appears under multiple labels: {locations}.",
                suggestion="Resolve the example's intended label or rewrite it to make the distinction explicit.",
            ))

    # Compare label descriptions with a simple token-overlap heuristic.
    described = [(label.name, label.description) for label in spec.labels if label.description]
    for left_index, (left_name, left_description) in enumerate(described):
        for right_name, right_description in described[left_index + 1:]:
            similarity = jaccard_similarity(left_description, right_description)
            shared_terms = len(tokens(left_description) & tokens(right_description))
            if similarity >= _OVERLAP_THRESHOLD and shared_terms >= _MIN_SHARED_TERMS:
                diagnostics.append(Diagnostic(
                    code="SPEC006", severity="warning", location="labels.*.description",
                    message=(
                        f"Descriptions for '{left_name}' and '{right_name}' use many of the same terms "
                        f"(lexical overlap {similarity:.0%}). This may indicate unclear boundaries."
                    ),
                    suggestion="Clarify when to choose each label and add contrasting examples.",
                ))

    guideline_ids: set[str] = set()
    valid_names = {label.name.casefold() for label in spec.labels}
    for index, guideline in enumerate(spec.guidelines):
        location = f"guidelines[{index}]"
        if guideline.id.casefold() in guideline_ids:
            diagnostics.append(Diagnostic(
                code="SPEC007", severity="error", location=f"{location}.id",
                message=f"Guideline id '{guideline.id}' is duplicated.",
                suggestion="Use a unique, stable id for every guideline.",
            ))
        guideline_ids.add(guideline.id.casefold())

        if not guideline.text and not guideline.applies_to and not guideline.excludes:
            diagnostics.append(Diagnostic(
                code="SPEC008", severity="warning", location=location,
                message=f"Guideline '{guideline.id}' contains no text or structured conditions.",
                suggestion="Add an instruction, or remove this empty guideline.",
            ))

        referenced = set(guideline.applies_to) | set(guideline.excludes)
        for label_name in sorted(referenced, key=str.casefold):
            if label_name.casefold() not in valid_names:
                diagnostics.append(Diagnostic(
                    code="SPEC009", severity="error", location=location,
                    message=f"Guideline '{guideline.id}' refers to unknown label '{label_name}'.",
                    suggestion="Use an existing label name or add the missing label to the spec.",
                ))

        overlap = {name.casefold() for name in guideline.applies_to} & {
            name.casefold() for name in guideline.excludes
        }
        if overlap:
            conflicting = sorted(overlap)
            diagnostics.append(Diagnostic(
                code="SPEC010", severity="error", location=location,
                message=(f"Guideline '{guideline.id}' both includes and excludes: "
                         + ", ".join(conflicting) + "."),
                suggestion="Remove the contradictory label reference from either 'applies_to' or 'excludes'.",
            ))

    return diagnostics
