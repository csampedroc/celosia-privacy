"""Development tool: download the guides in sources.yaml and store them as Markdown."""

import re
import urllib.request
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path

import yaml

from celosia.rag.corpus import CORPUS_ROOT, body_sha256, render_document

ALLOWED_PREFIX = "https://ssd.eff.org/"
HEADINGS = {"h1": "#", "h2": "##", "h3": "###", "h4": "####"}
BLOCKS = {*HEADINGS, "p", "li"}
SKIPPED = {"script", "style", "img", "iframe", "button"}


class EffArticle(HTMLParser):
    """Collect the title and body of an EFF guide, dropping navigation and widgets."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.blocks: list[str] = []
        self._content_divs: list[bool] = []
        self._skip_depth = 0
        self._block: str | None = None
        self._text: list[str] = []

    def _in_body(self) -> bool:
        return sum(self._content_divs) >= 2

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = (dict(attrs).get("class") or "").split()
        if tag == "div":
            self._content_divs.append("content" in classes)
        if self._skip_depth or tag in SKIPPED or "anchor" in classes:
            self._skip_depth += tag not in {"img"}
            return
        if tag == "br":
            self._text.append(" ")
        elif tag in BLOCKS and (self._in_body() or tag == "h1"):
            self._block, self._text = tag, []

    def handle_endtag(self, tag: str) -> None:
        if tag == "div" and self._content_divs:
            self._content_divs.pop()
        if self._skip_depth:
            self._skip_depth -= 1
            return
        if tag != self._block:
            return
        text = re.sub(r"\s+", " ", "".join(self._text)).strip()
        text = re.sub(r" ([.,;:!?)])", r"\1", text)
        if tag == "h1":
            self.title = self.title or text
        elif text:
            prefix = HEADINGS.get(tag, "-" if tag == "li" else "")
            self.blocks.append(f"{prefix} {text}".strip())
        self._block = None

    def handle_data(self, data: str) -> None:
        if self._block and not self._skip_depth:
            self._text.append(data)


def html_to_markdown(html: str) -> tuple[str, str]:
    article = EffArticle()
    article.feed(html)
    if not article.title or not article.blocks:
        raise ValueError("no article found")
    return article.title, f"# {article.title}\n\n" + "\n\n".join(article.blocks) + "\n"


def fetch(url: str) -> str:
    if not url.startswith(ALLOWED_PREFIX):
        raise ValueError(f"not an EFF Surveillance Self-Defense URL: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "celosia-corpus-builder"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")  # type: ignore[no-any-return]


def build(root: Path = CORPUS_ROOT) -> None:
    sources = yaml.safe_load((root / "sources.yaml").read_text(encoding="utf-8"))
    retrieved_at = datetime.now(UTC).date().isoformat()
    for page in sources["pages"]:
        for lang in ("en", "es"):
            title, body = html_to_markdown(fetch(page[lang]))
            front_matter = {
                "title": title,
                "url": page[lang],
                "lang": lang,
                "license": sources["license"],
                "license_url": sources["license_url"],
                "attribution": sources["attribution"],
                "retrieved_at": retrieved_at,
                "sha256": body_sha256(body),
            }
            target = root / "eff" / lang / f"{page['id']}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(render_document(front_matter, body), encoding="utf-8")
            print(f"{target.relative_to(root)}: {len(body.split())} words")


if __name__ == "__main__":
    build()
