from celosia.models import MAX_EVIDENCE_CHARS, CheckResult, Status


def test_evidence_and_reason_are_cleaned_and_truncated() -> None:
    hostile = "\x1b[31mevil\x07 " + "x" * 500
    result = CheckResult(
        check_id="c",
        status=Status.UNKNOWN,
        platform="linux",
        reason=hostile,
        evidence={"ssid\n": hostile},
        duration_ms=0,
    )

    assert result.reason is not None
    assert "\x1b" not in result.reason and "\x07" not in result.reason
    assert len(result.reason) == MAX_EVIDENCE_CHARS
    assert result.evidence["ssid"].startswith("[31mevil")
    assert len(result.evidence["ssid"]) == MAX_EVIDENCE_CHARS
