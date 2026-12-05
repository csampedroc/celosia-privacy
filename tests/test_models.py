import pytest

from celosia.models import MAX_EVIDENCE_CHARS, CheckResult, Lang, Localized, Status


def test_evidence_is_cleaned_and_truncated() -> None:
    hostile = "\x1b[31mevil\x07 " + "x" * 500
    result = CheckResult(
        check_id="c",
        status=Status.UNKNOWN,
        platform="linux",
        evidence={"ssid\n": hostile},
        duration_ms=0,
    )

    assert "\x1b" not in result.evidence["ssid"] and "\x07" not in result.evidence["ssid"]
    assert result.evidence["ssid"].startswith("[31mevil")
    assert len(result.evidence["ssid"]) == MAX_EVIDENCE_CHARS


@pytest.mark.parametrize(("lang", "expected"), [(Lang.ES, "hola"), ("es", "hola"), ("en", "hi")])
def test_localized_text_accepts_enum_or_plain_code(lang: Lang, expected: str) -> None:
    assert Localized(es="hola", en="hi").get(lang) == expected
