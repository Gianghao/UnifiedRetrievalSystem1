"""Convert Thiện's synthetic chat corpus (agenda-bench/chat_dataset.py) into our fixture format.

Same corpus, queries and gold labels as his BM25 runs, so dense and BM25 can be compared directly.
chunk_id chat_000123 == his position index 123 (gold_id in agenda-bench/*_result.json).

Run from retrieval/dense:  python fixtures/chat_to_fixtures.py [N_CHUNKS]   (default 10000)
Writes data/chat_<N>/chunks.jsonl, queries.jsonl, qrels.tsv (data/ is gitignored).
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "agenda-bench"))
from chat_dataset import build  # noqa: E402

CONV = "conv_chat"  # his corpus is one flat conversation


def main(n=10000):
    corpus, queries = build(n, seed=11)  # seed 11 = the seed his result files used
    out = Path("data") / f"chat_{n}"
    out.mkdir(parents=True, exist_ok=True)

    with open(out / "chunks.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for i, text in enumerate(corpus):
            # shortcut: long contract/transcript chunks are also labelled "message"; the generator doesn't record which.
            chunk = {"chunk_id": f"chat_{i:06d}", "conversation_id": CONV, "source_type": "message",
                     "source_id": "chat_dataset_seed11", "location": {"message_id": f"m_{i:06d}"}, "text": text}
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    scored = [q for q in queries if q["type"] != "warmup"]  # he leaves warmup queries out of scoring too
    with open(out / "queries.jsonl", "w", encoding="utf-8", newline="\n") as fq, \
         open(out / "qrels.tsv", "w", encoding="utf-8", newline="\n") as fr:
        for j, q in enumerate(scored):
            qid = f"cq_{j:03d}"
            fq.write(json.dumps({"query_id": qid, "text": q["text"], "query_type": q["type"],
                                 "authorized_conversation_ids": [CONV]}, ensure_ascii=False) + "\n")
            if q["gold"] is not None:  # unanswerable queries get no qrels row
                fr.write(f"{qid}\tchat_{q['gold']:06d}\n")

    print(f"Wrote {len(corpus)} chunks, {len(scored)} queries to {out}")


if __name__ == "__main__":
    main(*map(int, sys.argv[1:]))
