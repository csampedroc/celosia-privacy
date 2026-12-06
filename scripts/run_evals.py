"""Measure retrieval quality on evals/cases.yaml and write a Markdown report."""

from dataclasses import dataclass
from pathlib import Path

import yaml

from celosia.catalog import load_catalog
from celosia.models import Lang, Platform, Reason
from celosia.rag.retrieve import Retriever, all_chunks, build_query

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "evals" / "cases.yaml"
REPORT = ROOT / "evals" / "results" / "retrieval-bm25.md"
RECALL_TARGET = 0.8


@dataclass(frozen=True)
class CaseResult:
    name: str
    recall: float
    same_language: bool
    retrieved: list[str]


def evaluate(cases_path: Path = CASES, use_mapping: bool = True) -> list[CaseResult]:
    definitions = {definition.id: definition for definition in load_catalog()}
    retriever = Retriever(all_chunks())
    results = []
    for case in yaml.safe_load(cases_path.read_text(encoding="utf-8"))["cases"]:
        lang, platform = Lang(case["lang"]), Platform(case["platform"])
        reason = Reason(case["reason"]) if case["reason"] else None
        query = build_query(definitions[case["check_id"]], platform, lang, reason)
        chunks = retriever.search(query, lang, case["check_id"], use_mapping=use_mapping)
        ids = [chunk.chunk_id for chunk in chunks]
        found = [
            ref for ref in case["expected"] if any(chunk_id.startswith(ref) for chunk_id in ids)
        ]
        fields = (case["check_id"], case["status"], platform.value, lang.value, case["reason"])
        name = " ".join(field for field in fields if field)
        results.append(
            CaseResult(
                name, len(found) / len(case["expected"]), all(c.lang == lang for c in chunks), ids
            )
        )
    return results


def mean_recall(results: list[CaseResult]) -> float:
    return sum(r.recall for r in results) / len(results)


def render(results: list[CaseResult], without_mapping: list[CaseResult]) -> str:
    recall = mean_recall(results)
    language = sum(r.same_language for r in results) / len(results)
    rows = "\n".join(
        f"| {r.name} | {r.recall:.2f} | {'yes' if r.same_language else 'no'} |" for r in results
    )
    return (
        "# Retrieval evaluation (BM25 + mapping bonus)\n\n"
        f"- Cases: {len(results)}\n"
        f"- Mean recall@4: {recall:.2f} (target ≥ {RECALL_TARGET})\n"
        f"- Mean recall@4 with BM25 alone, no mapping bonus: {mean_recall(without_mapping):.2f}\n"
        f"- Chunks in the requested language: {language:.0%}\n\n"
        "| Case | Recall@4 | Same language |\n|---|---|---|\n"
        f"{rows}\n"
    )


if __name__ == "__main__":
    report = render(evaluate(), evaluate(use_mapping=False))
    REPORT.write_text(report, encoding="utf-8")
    print(report.split("\n\n| Case")[0])
