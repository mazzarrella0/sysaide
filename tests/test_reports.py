import json

import pytest

from sysaide.core import analysis, reports
from sysaide.core.scanner import App


def sample():
    return analysis.build_report([App("McAfee LiveSafe", "1", "McAfee", 900)])


def test_roundtrip():
    path = reports.save(sample())
    loaded = reports.load(path)
    assert loaded["apps"][0]["name"] == "McAfee LiveSafe"
    assert loaded["apps"][0]["risk"] == "LOW"


def test_newest_first():
    reports.save(sample())
    second = reports.save(sample())
    assert reports.list_reports()[0][0] == second


@pytest.mark.parametrize(
    ("field", "value"),
    [("risk", "PWNED"), ("reason", "reason.x\x1b[31m"), ("reason", 5)],
)
def test_tampered_rows_are_rejected(tmp_path, field, value):
    data = sample()
    data["apps"][0][field] = value
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(data))
    with pytest.raises(reports.ReportError):
        reports.load(bad)


def test_garbage_and_wrong_schema_are_rejected(tmp_path):
    for content in ("not json", "[]", json.dumps({"schema": 99, "apps": []})):
        bad = tmp_path / "bad.json"
        bad.write_text(content)
        with pytest.raises(reports.ReportError):
            reports.load(bad)


def test_list_skips_broken_files():
    reports.save(sample())
    (reports.report_dir() / "scan-broken.json").write_text("{")
    assert len(reports.list_reports()) == 1
