"""Hand-worked check of eval/score.py.   python -I eval/test_score.py

3 answerable questions + 1 unanswerable, worked by hand:
  q1 gold A[10,20]: rank1 = B[10,20] (wrong recording), rank2 = A[0,30] (overlap 10 s) -> hit at rank 2
  q2 gold A[40,50]: rank1 = A[45,75] (overlap 5 s)                                     -> hit at rank 1
  q3 gold B[0,10]:  rank1 = B[9.5,39.5] (overlap 0.5 s < 1 s), rank2 = C[0,30]          -> miss
  Recall@10 = 2/3 = 0.667
  MRR@10    = (1/2 + 1 + 0) / 3 = 0.5
  nDCG@10   = (1/log2(3) + 1/log2(2) + 0) / 3 = (0.6309 + 1) / 3 = 0.544
  Citation (top-1 correct, among the 2 queries with a hit) = q2 only = 1/2 = 0.5
  Candidate recall@50: q1 has A[0,30], q2 has A[45,75], q3 has B[0,30] in candidates = 3/3 = 1.0
  u1 is unanswerable: not in any denominator above, its top-1 score is reported (0.2).
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # noqa: E402

Q = [
    {"query_id": "q1", "answerable": True, "fact_type": "name", "gold": {"source_id": "A", "start_seconds": 10, "end_seconds": 20}},
    {"query_id": "q2", "answerable": True, "fact_type": "number", "gold": {"source_id": "A", "start_seconds": 40, "end_seconds": 50}},
    {"query_id": "q3", "answerable": True, "fact_type": "number", "gold": {"source_id": "B", "start_seconds": 0, "end_seconds": 10}},
    {"query_id": "u1", "answerable": False, "fact_type": None, "gold": None},
]


def row(q, rank, src, s, e, score_=0.5, cand=None):
    return {"run_id": "t", "query_id": q, "method": "test", "rank": rank, "candidate_rank": cand,
            "chunk_id": f"{src}:{s}", "score": score_, "source_id": src, "start_seconds": s, "end_seconds": e}


RUN = [
    row("q1", 1, "B", 10, 20), row("q1", 2, "A", 0, 30), row("q1", None, "A", 0, 30, cand=7),
    row("q2", 1, "A", 45, 75, cand=1),
    row("q3", 1, "B", 9.5, 39.5), row("q3", 2, "C", 0, 30), row("q3", None, "B", 0, 30, cand=3),
    row("u1", 1, "C", 0, 30, score_=0.2),
]


class HandWorked(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            for r in RUN:
                f.write(json.dumps(r) + "\n")
        self.s = score.score_run(Q, self.path)

    def tearDown(self):
        os.remove(self.path)

    def test_numbers_match_hand_calculation(self):
        s = self.s
        self.assertEqual((s["n_answerable"], s["n_unanswerable"], s["hits_at_10"]), (3, 1, 2))
        self.assertEqual(s["recall_at_10"], 0.667)
        self.assertEqual(s["mrr_at_10"], 0.5)
        self.assertEqual(s["ndcg_at_10"], 0.544)
        self.assertEqual(s["citation_acc_top1_given_hit"], 0.5)
        self.assertEqual(s["candidate_recall_at_50"], 1.0)
        self.assertEqual(s["unanswerable_top1_scores"], {"u1": 0.2})
        self.assertEqual(s["recall_at_10_by_fact_type"], {"name": "1/1", "number": "1/2"})

    def test_overlap_rule(self):
        g = {"source_id": "A", "start_seconds": 10, "end_seconds": 20}
        self.assertTrue(score.is_hit({"source_id": "A", "start_seconds": 19, "end_seconds": 40}, g))   # exactly 1 s
        self.assertFalse(score.is_hit({"source_id": "A", "start_seconds": 19.5, "end_seconds": 40}, g))
        self.assertFalse(score.is_hit({"source_id": "B", "start_seconds": 10, "end_seconds": 20}, g))
        self.assertFalse(score.is_hit({"source_id": "A", "start_seconds": None, "end_seconds": None}, g))  # chat chunk

    def test_query_with_no_rows_scores_zero(self):
        s = score.score_run(Q + [{"query_id": "q4", "answerable": True, "fact_type": "name",
                                  "gold": {"source_id": "A", "start_seconds": 0, "end_seconds": 5}}], self.path)
        self.assertEqual(s["n_answerable"], 4)
        self.assertEqual(s["recall_at_10"], 0.5)
        self.assertIn("q4", s["missing_queries"])


if __name__ == "__main__":
    unittest.main()
