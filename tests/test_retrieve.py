import pytest

from celosia.catalog import load_catalog
from celosia.i18n import REASONS
from celosia.models import Lang, Platform, Reason
from celosia.rag.retrieve import build_query, fuse


def test_mapped_chunks_outrank_unmapped_ones() -> None:
    assert fuse([[0, 1, 2]], boosted={2}) == [2, 0, 1]


@pytest.mark.parametrize(("reason", "lang"), [(None, Lang.ES), (Reason.NEEDS_ADMIN, Lang.EN)])
def test_query_uses_only_catalog_and_reason_texts(reason: Reason | None, lang: Lang) -> None:
    definition = next(d for d in load_catalog() if d.id == "disk_encryption")

    query = build_query(definition, Platform.MACOS, lang, reason)

    assert definition.title.get(lang) in query
    assert definition.how_to_fix[Platform.MACOS].get(lang) in query
    assert (REASONS[reason][lang] in query) if reason else True
