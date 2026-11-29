import json
from pathlib import Path

D = Path(__file__).parent.parent / "sysaide" / "locales"


def test_locale_key_parity():
    en = set(json.load(open(D / "en.json", encoding="utf-8")))
    idn = set(json.load(open(D / "id.json", encoding="utf-8")))
    assert en == idn
