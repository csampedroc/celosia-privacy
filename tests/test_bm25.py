from celosia.rag.bm25 import BM25, tokenize


def test_tokenize_ignores_case_accents_and_stopwords() -> None:
    assert (
        tokenize("El Cifrado de TU disco")
        == tokenize("el cifrádo de tu Disco")
        == ["cifrado", "disco"]
    )


def test_rare_query_terms_rank_their_documents_first() -> None:
    bm25 = BM25(["firewall blocks connections", "disk encryption protects data", "data data data"])

    scores = bm25.scores("encryption data")

    assert scores.index(max(scores)) == 1
    assert scores[0] == 0
