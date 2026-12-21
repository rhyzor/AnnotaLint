from annotalint.loader import parse_spec_data
from annotalint.validators.spec import validate_spec


def test_reports_missing_description_and_examples():
    spec = parse_spec_data({
        "name": "test",
        "labels": [{"name": "positive"}],
    })
    found = {item.code for item in validate_spec(spec)}
    assert "SPEC003" in found
    assert "SPEC004" in found


def test_reports_duplicate_example_across_labels():
    spec = parse_spec_data({
        "name": "test",
        "labels": [
            {"name": "positive", "description": "Happy feedback", "examples": ["Great product!"]},
            {"name": "negative", "description": "Unhappy feedback", "examples": [" GREAT product! "]},
        ],
    })
    found = {item.code for item in validate_spec(spec)}
    assert "SPEC005" in found


def test_reports_overlapping_descriptions():
    spec = parse_spec_data({
        "name": "test",
        "labels": [
            {
                "name": "billing_question",
                "description": "Questions about invoices, payments, charges and billing issues",
                "examples": ["Why was I charged?"],
            },
            {
                "name": "payment_problem",
                "description": "Problems about invoices, payments, charges and billing issues",
                "examples": ["My payment failed"],
            },
        ],
    })
    found = {item.code for item in validate_spec(spec)}
    assert "SPEC006" in found


def test_reports_conflicting_guideline_scope_and_unknown_label():
    spec = parse_spec_data({
        "name": "test",
        "labels": [{"name": "billing", "description": "Payment issues", "examples": ["Payment failed"]}],
        "guidelines": [
            {"id": "rule-1", "text": "Example rule", "applies_to": ["billing"], "excludes": ["billing", "unknown"]}
        ],
    })
    found = {item.code for item in validate_spec(spec)}
    assert "SPEC009" in found
    assert "SPEC010" in found


def test_case_insensitive_duplicate_label_names():
    spec = parse_spec_data({
        "name": "test",
        "labels": [
            {"name": "Billing", "description": "Payment issues", "examples": ["Payment failed"]},
            {"name": "billing", "description": "Other payment issues", "examples": ["Invoice missing"]},
        ],
    })
    assert "SPEC002" in {item.code for item in validate_spec(spec)}
