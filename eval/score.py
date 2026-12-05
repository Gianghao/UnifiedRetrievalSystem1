"""The one scorer for the 9 Dec audio-robustness study (owner: Xuân Ngân).

python -I eval/score.py <questions.jsonl> <run.jsonl> [<run2.jsonl> ...]

Question file: one JSON object per line (see docs/evaluation/audio-robustness-protocol.md, section 7).
  {"query_id", "query", "answerable", "gold": {"source_id", "start_seconds", "end_seconds"} | null, ...}

Run file: one JSON row per returned result, the team's agreed fields
  run_id, query_id, method, rank, chunk_id, score, ... plus source_id, start_seconds, end_seconds.
  Ranks 1-10 are the final list. Rows with rank up to 50 may be given as candidate rows with
  "candidate_rank" (dense/BM25/RRF list before reranking); if no candidate rows exist,
  candidate recall@50 is reported as null.

A hit = a returned chunk from the gold source_id whose [start, end] overlaps the gold
window by at least MIN_OVERLAP_S seconds. One gold per query, so Recall@10 = Complete Evidence@10.
Unanswerable queries are never mixed into Recall; they are counted and reported separately.
"""
import json
import math
import sys
from collections import defaultdict

TOP_K = 10
CAND_K = 50
MIN_OVERLAP_S = 1.0


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def is_hit(row, gold):
    if row.get("source_id") != gold["source_id"] or row.get("start_seconds") is None:
        return False
    return overlap(row["start_seconds"], row["end_seconds"], gold["start_seconds"], gold["end_seconds"]) >= MIN_OVERLAP_S


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def read_run(path):
    """-> (final: qid -> rows sorted by rank, candidates: qid -> rows sorted by candidate_rank)."""
    final, cand = defaultdict(list), defaultdict(list)
    for r in read_jsonl(path):
        if r.get("rank") is not None:
            final[r["query_id"]].append(r)
        if r.get("candidate_rank") is not None:
            cand[r["query_id"]].append(r)
    final = {q: sorted(v, key=lambda r: r["rank"])[:TOP_K] for q, v in final.items()}
    cand = {q: sorted(v, key=lambda r: r["candidate_rank"])[:CAND_K] for q, v in cand.items()}
    return final, cand


def score_query(q, final_rows, cand_rows):
    gold = q["gold"]
    first = next((i for i, r in enumerate(final_rows, 1) if is_hit(r, gold)), None)
    return {
        "query_id": q["query_id"],
        "fact_type": q.get("fact_type"),
        "hit_rank": first,
        "recall_at_10": 1.0 if first else 0.0,
        "rr_at_10": 1.0 / first if first else 0.0,
        "ndcg_at_10": 1.0 / math.log2(first + 1) if first else 0.0,   # binary relevance, one gold: IDCG = 1
        "cand_hit": (any(is_hit(r, gold) for r in cand_rows) if cand_rows else None),
        # citation: does the TOP-1 result point at the right second of the right recording?
        "citation_top1": bool(final_rows) and is_hit(final_rows[0], gold),
        "top1_score": final_rows[0].get("score") if final_rows else None,
    }


def score_run(questions, run_path):
    final, cand = read_run(run_path)
    answerable = [q for q in questions if q["answerable"]]
    unans = [q for q in questions if not q["answerable"]]
    per = [score_query(q, final.get(q["query_id"], []), cand.get(q["query_id"], [])) for q in answerable]
    n = len(per)
    hits = [p for p in per if p["hit_rank"]]
    cand_known = [p for p in per if p["cand_hit"] is not None]
    by_type = defaultdict(list)
    for p in per:
        by_type[p["fact_type"]].append(p["recall_at_10"])
    run_ids = {r.get("run_id") for rows in final.values() for r in rows}
    return {
        "run_file": run_path,
        "run_id": sorted(x for x in run_ids if x),
        "n_answerable": n,
        "n_unanswerable": len(unans),
        "hits_at_10": len(hits),
        "recall_at_10": round(len(hits) / n, 3) if n else None,
        "mrr_at_10": round(sum(p["rr_at_10"] for p in per) / n, 3) if n else None,
        "ndcg_at_10": round(sum(p["ndcg_at_10"] for p in per) / n, 3) if n else None,
        "candidate_recall_at_50": round(sum(p["cand_hit"] for p in cand_known) / len(cand_known), 3) if cand_known else None,
        # denominator: answerable queries that have a hit in the top 10
        "citation_acc_top1_given_hit": round(sum(p["citation_top1"] for p in hits) / len(hits), 3) if hits else None,
        "recall_at_10_by_fact_type": {t: f"{int(sum(v))}/{len(v)}" for t, v in sorted(by_type.items(), key=lambda x: str(x[0]))},
        "unanswerable_top1_scores": {q["query_id"]: (final.get(q["query_id"]) or [{}])[0].get("score") for q in unans},
        "missing_queries": [q["query_id"] for q in questions if q["query_id"] not in final],
        "per_query": per,
    }


def main(qpath, *runs):
    questions = read_jsonl(qpath)
    out = [score_run(questions, r) for r in runs]
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"\n{'run':55s} {'hits':>6s} {'R@10':>5s} {'MRR':>5s} {'nDCG':>5s} {'cR@50':>5s} {'cite':>5s}", file=sys.stderr)
    for s in out:
        f = lambda x: "  -  " if x is None else f"{x:.3f}"
        print(f"{s['run_file'][-55:]:55s} {s['hits_at_10']:>3d}/{s['n_answerable']:<2d} {f(s['recall_at_10'])} "
              f"{f(s['mrr_at_10'])} {f(s['ndcg_at_10'])} {f(s['candidate_recall_at_50'])} {f(s['citation_acc_top1_given_hit'])}",
              file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
