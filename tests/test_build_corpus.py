from pathlib import Path

import pytest

from scripts.build_corpus import fetch, html_to_markdown

FIXTURE = Path(__file__).parent / "fixtures" / "corpus" / "article.html"


def test_converts_article_body_to_markdown() -> None:
    title, body = html_to_markdown(FIXTURE.read_text(encoding="utf-8"))

    assert title == "Lock Your Laptop"
    assert body == (
        "# Lock Your Laptop\n\n"
        "Locking protects your data.\n\n"
        "## Why it matters\n\n"
        "- Set a short delay\n\n"
        "- Use a strong password\n"
    )


def test_rejects_page_without_article() -> None:
    with pytest.raises(ValueError, match="no article"):
        html_to_markdown("<html><body><p>Nothing here</p></body></html>")


def test_fetch_only_reaches_eff_guides() -> None:
    with pytest.raises(ValueError, match="not an EFF"):
        fetch("https://example.com/module/anything")
