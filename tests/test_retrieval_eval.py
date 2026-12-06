from scripts.run_evals import RECALL_TARGET, evaluate, mean_recall


def test_retrieval_meets_evaluation_targets() -> None:
    results = evaluate()

    assert mean_recall(results) >= RECALL_TARGET
    assert all(result.same_language for result in results)
