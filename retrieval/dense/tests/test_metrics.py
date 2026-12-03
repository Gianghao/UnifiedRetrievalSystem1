import pytest

from metrics import recall_at_k, reciprocal_rank

CASES = [
    # (retrieved, relevant, expected_recall, expected_rr)
    (["A", "x", "y", "B", "z"], {"A", "B"}, 1.0, 1.0),
    (["x", "y", "C", "z", "w"], {"C"}, 1.0, 1 / 3),
    (["x", "y", "z", "w", "v"], {"D", "E"}, 0.0, 0.0),
]


@pytest.mark.parametrize("retrieved, relevant, rec, rr", CASES)
def test_worked_example(retrieved, relevant, rec, rr):
    assert recall_at_k(retrieved, relevant, 5) == pytest.approx(rec)
    assert reciprocal_rank(retrieved, relevant, 5) == pytest.approx(rr)


def test_k_cuts_the_list():
    # "B" is at rank 4, so @3 must not count it
    assert recall_at_k(["A", "x", "y", "B"], {"A", "B"}, 3) == pytest.approx(0.5)


def test_k_cuts_reciprocal_rank():
    assert reciprocal_rank(["x", "y", "z", "A"], {"A"}, 3) == 0.0


def test_duplicates_count_once():
    assert recall_at_k(["A", "A"], {"A", "B"}, 5) == pytest.approx(0.5)


@pytest.mark.parametrize("fn", [recall_at_k, reciprocal_rank])
def test_no_relevant_chunks_raises(fn):
    # Unanswerable queries must be skipped by the caller, not scored as 0.
    with pytest.raises(ValueError):
        fn(["A"], set(), 5)
