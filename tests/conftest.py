import pytest

from sysaide.core import audit
from sysaide.i18n import set_language


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Never touch the real ~/.sysaide during tests."""
    monkeypatch.setattr(audit, "LOG_DIR", tmp_path)
    monkeypatch.setattr(audit, "LOG_FILE", tmp_path / "audit.log")
    set_language("en")
