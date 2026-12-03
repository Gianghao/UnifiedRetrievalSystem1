"""Step 5: score run files against the qrels, per query type.

python evaluate.py <dataset> <k> <run.jsonl> [<run2.jsonl> ...]
e.g. python evaluate.py chat_10000 10 runs/chat_10000_bge-m3_top10.jsonl runs/chat_10000_e5-small_top10.jsonl
One column per run file, so models can be compared side by side.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

from fixtures.load_data import load_dataset
from metrics import recall_at_k, reciprocal_rank


def read_run(path):
    """query_id -> chunk_ids in rank order. The file has one line per RESULT ROW."""
    ranked = defaultdict(list)  # query_id -> [(rank, chunk_id), ...]
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            ranked[r["query_id"]].append((r["rank"], r["chunk_id"]))
    return {qid: [cid for _rank, cid in sorted(hits)] for qid, hits in ranked.items()}  # don't trust file order


def score_run(ranked, queries, qrels, k):
    """Per-query scores. Loops over QUERIES, so a query with no rows scores 0 instead of vanishing.

    Returns (rows, skipped): rows = [(query_id, query_type, recall, rr)], skipped = unanswerable query_ids.
    """
    rows, skipped = [], []
    for q in queries:
        qid = q["query_id"]
        if qid not in qrels:  # unanswerable: no correct chunk exists, so recall/RR are undefined
            skipped.append(qid)
            continue
        retrieved = ranked.get(qid, [])
        rows.append((qid, q["query_type"], recall_at_k(retrieved, qrels[qid], k),
                     reciprocal_rank(retrieved, qrels[qid], k)))
    return rows, skipped


def summarise(rows):
    """{query_type: (n, mean recall, mean rr)} plus "ALL"."""
    groups = defaultdict(list)
    for _qid, qtype, rec, rr in rows:
        groups[qtype].append((rec, rr))
        groups["ALL"].append((rec, rr))
    return {t: (len(v), sum(r for r, _ in v) / len(v), sum(rr for _, rr in v) / len(v))
            for t, v in groups.items()}


def main(dataset="toy", k="5", *run_paths):
    k = int(k)
    run_paths = run_paths or [f"runs/{dataset}_bge-m3_top{k}.jsonl"]
    _chunks, queries, qrels = load_dataset(dataset)

    summaries, names = [], []
    for path in run_paths:
        rows, skipped = score_run(read_run(path), queries, qrels, k)
        summaries.append(summarise(rows))
        names.append(Path(path).stem.removeprefix(f"{dataset}_"))
        if len(queries) <= 20:  # small sets: show every query
            for qid, qtype, rec, rr in rows:
                print(f"  {qid}  {qtype:14} R@{k}={rec:.2f}  RR={rr:.2f}")

    print(f"\n{dataset}, k={k}: {len(rows)} scored, skipped {len(skipped)} unanswerable "
          f"({', '.join(skipped[:3])}{', ...' if len(skipped) > 3 else ''})")
    types = [t for t in summaries[0] if t != "ALL"] + ["ALL"]
    print(f"{'query_type':16} {'n':>3}  " + "  ".join(f"{n[:22]:>22}" for n in names))
    print(f"{'':16} {'':>3}  " + "  ".join(f"{f'R@{k} / MRR@{k}':>22}" for _ in names))
    for t in types:
        n = summaries[0][t][0]
        cells = "  ".join(f"{s[t][1]:>10.3f} / {s[t][2]:<9.3f}" for s in summaries)
        print(f"{t:16} {n:>3}  {cells}")


if __name__ == "__main__":
    main(*sys.argv[1:])
