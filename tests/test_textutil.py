from sysaide.core.textutil import fmt_size, sanitize


def test_sanitize_strips_escape_sequences():
    assert sanitize("Evil\x1b[31m App\x07") == "Evil[31m App"


def test_sanitize_keeps_normal_text_and_turns_odd_spaces_into_spaces():
    assert sanitize("Microsoft\xa0Edge") == "Microsoft Edge"
    assert sanitize("a\nb") == "a b"


def test_fmt_size():
    assert fmt_size(0) == "-"
    assert fmt_size(512) == "512 MB"
    assert fmt_size(2048) == "2.0 GB"
