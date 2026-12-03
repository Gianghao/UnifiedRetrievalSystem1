import pytest

from evaluate import score_run, summarise

QUERIES = [
    {"query_id": "q1", "query_type": "paraphrase"},
    {"query_id": "q2", "query_type": "paraphrase"},
    {"query_id": "q3", "query_type": "exact"},   # returned nothing -> must score 0, not vanish
    {"query_id": "q4", "query_type": "unanswerable"},  # no qrels row -> skipped
]
QRELS = {"q1": {"A"}, "q2": {"B", "C"}, "q3": {"D"}}
RANKED = {"q1": ["A", "x"], "q2": ["x", "B"]}


def test_score_run_counts_empty_and_skips_unanswerable():
    rows, skipped = score_run(RANKED, QUERIES, QRELS, k=10)
    assert skipped == ["q4"]
    assert [(r[0], r[2], r[3]) for r in rows] == [
        ("q1", 1.0, 1.0), ("q2", 0.5, 0.5), ("q3", 0.0, 0.0)]


def test_summarise_means_per_type_and_all():
    rows, _ = score_run(RANKED, QUERIES, QRELS, k=10)
    s = summarise(rows)
    assert s["paraphrase"] == (2, pytest.approx(0.75), pytest.approx(0.75))
    assert s["ALL"] == (3, pytest.approx(0.5), pytest.approx(0.5))
