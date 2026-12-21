import json
from pathlib import Path

from annotalint.cli import main


def test_init_and_json_audit(tmp_path: Path):
    spec = tmp_path / "guidelines.yaml"
    assert main(["init", str(spec)]) == 0
    assert spec.exists()

    report = tmp_path / "report.json"
    exit_code = main(["audit", str(spec), "--format", "json", "--output", str(report)])
    assert exit_code in (0, 1)
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["spec_name"] == "Customer support intents"
    assert "diagnostics" in payload


def test_refuses_to_overwrite_without_force(tmp_path: Path):
    spec = tmp_path / "guidelines.yaml"
    spec.write_text("existing", encoding="utf-8")
    assert main(["init", str(spec)]) == 2
    assert spec.read_text(encoding="utf-8") == "existing"
