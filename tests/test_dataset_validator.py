from annotalint.loader import parse_spec_data
from annotalint.validators.dataset import validate_dataset


def _spec():
    return parse_spec_data({
        "name": "support",
        "labels": [
            {"name": "billing", "description": "Payment questions", "examples": ["Payment failed"]},
            {"name": "technical", "description": "Software bugs", "examples": ["App crashed"]},
        ],
    })


def test_dataset_unknown_label_and_missing_label_coverage():
    summary, diagnostics = validate_dataset(
        _spec(),
        [
            {"text": "Payment failed", "label": "billing"},
            {"text": "Mystery", "label": "other"},
        ],
        path="data.jsonl",
        text_column="text",
        label_column="label",
    )
    codes = {item.code for item in diagnostics}
    assert "DATA005" in codes
    assert "DATA006" in codes
    assert summary.unknown_labels == {"other": 1}
    assert summary.label_counts == {"billing": 1, "technical": 0}


def test_duplicate_text_assigned_to_multiple_labels():
    summary, diagnostics = validate_dataset(
        _spec(),
        [
            {"text": "Same sentence", "label": "billing"},
            {"text": " SAME sentence! ", "label": "technical"},
        ],
        path="data.jsonl",
        text_column="text",
        label_column="label",
    )
    assert summary.conflicting_texts == 1
    assert "DATA007" in {item.code for item in diagnostics}


def test_empty_text_warning():
    summary, diagnostics = validate_dataset(
        _spec(), [{"text": "  ", "label": "billing"}],
        path="data.jsonl", text_column="text", label_column="label",
    )
    assert summary.empty_text_rows == 1
    assert "DATA002" in {item.code for item in diagnostics}


def test_missing_text_column_reported_once():
    _, diagnostics = validate_dataset(
        _spec(), [{"body": "one"}, {"body": "two"}],
        path="data.jsonl", text_column="text", label_column="label",
    )
    assert len([item for item in diagnostics if item.code == "DATA001"]) == 1
