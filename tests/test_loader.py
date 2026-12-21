import pytest

from annotalint.loader import SpecLoadError, parse_spec_data


def test_rejects_non_mapping_root():
    with pytest.raises(SpecLoadError, match="mapping"):
        parse_spec_data(["not", "a", "mapping"])


def test_rejects_unknown_version():
    with pytest.raises(SpecLoadError, match="Unsupported spec version"):
        parse_spec_data({"version": 2, "name": "test", "labels": []})


def test_rejects_invalid_examples_type():
    with pytest.raises(SpecLoadError, match="list of strings"):
        parse_spec_data({"name": "test", "labels": [{"name": "x", "examples": "not a list"}]})
