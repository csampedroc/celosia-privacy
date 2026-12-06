"""Okapi BM25 keyword ranking, small enough to read in one sitting."""

import math
import re
import unicodedata
from collections import Counter

K1 = 1.5
B = 0.75
ENGLISH_STOPWORDS = (
    "a an and are as at be but by can do for from has have if in is it no of on or so that the"
    " their this to was what when which who will with you your"
)
SPANISH_STOPWORDS = (
    "a al como con de del el en es esta este la las lo los mas no o para pero por que se si sin"
    " su sus tu tus un una uno y"
)
STOPWORDS = frozenset(f"{ENGLISH_STOPWORDS} {SPANISH_STOPWORDS}".split())


def tokenize(text: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    return [
        token
        for token in re.findall(r"[a-z0-9]+", plain)
        if token not in STOPWORDS and len(token) > 1
    ]


class BM25:
    def __init__(self, documents: list[str]) -> None:
        self._docs = [Counter(tokenize(document)) for document in documents]
        self._lengths = [sum(doc.values()) for doc in self._docs]
        self._avg_length = sum(self._lengths) / len(self._lengths) if self._docs else 0.0
        frequency = Counter(term for doc in self._docs for term in doc)
        total = len(self._docs)
        self._idf = {
            term: math.log(1 + (total - n + 0.5) / (n + 0.5)) for term, n in frequency.items()
        }

    def scores(self, query: str) -> list[float]:
        terms = [term for term in set(tokenize(query)) if term in self._idf]
        results = []
        for doc, length in zip(self._docs, self._lengths, strict=True):
            norm = K1 * (1 - B + B * length / self._avg_length)
            results.append(
                sum(self._idf[t] * doc[t] * (K1 + 1) / (doc[t] + norm) for t in terms if t in doc)
            )
        return results
