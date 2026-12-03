"""Step 4: dense search over the toy corpus with numpy."""

import json
import platform
import statistics
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

from config import MODEL_ID, MODEL_REVISION, MODELS
from fixtures.load_data import load_dataset

DENSE = Path(__file__).resolve().parent
# Same as Thien's strategies_bench.py (fp16, 512 tokens), so all runs are comparable and fit in 8 GB.
MAX_SEQ_LENGTH = 512


def load_model(key="bge-m3"):
    # No try/except: if CUDA or the download fails, crash loudly instead of returning None.
    m = MODELS[key]
    # Load straight into fp16 so peak VRAM reflects the fp16 model, not a temporary fp32 copy.
    model = SentenceTransformer(m["id"], revision=m["revision"], device="cuda",
                                model_kwargs={"dtype": torch.float16})
    model.max_seq_length = MAX_SEQ_LENGTH
    return model


def embed_chunks(model, chunks, prefix="") -> np.ndarray:
    """One normalised vector per chunk, same order as `chunks`. Shape (n, dims)."""
    sentences = [prefix + chunk["text"] for chunk in chunks]
    vecs = model.encode(sentences, normalize_embeddings=True, batch_size=32)
    return vecs.astype(np.float32)  # numpy has no fast fp16 matmul: fp16 search was ~5x slower


# Identifies model + revision in every row, so runs from different settings never get mixed.
RUN_ID = f"dense_bge-m3_{MODEL_REVISION[:7]}"


def search(model, query, chunks, chunk_vecs, k=5, run_id=RUN_ID, query_prefix="") -> list[dict]:
    """Return the top-k rows for one query, one dict per result.

    Row fields follow Thien's interface proposal (agenda-preparation.md):
    run_id, query_id, method, rank, chunk_id, score, candidate_rank, t_candidate, t_rerank, t_total.
    Times are in milliseconds, like his benchmark. Dense has no reranker, so
    candidate_rank and t_rerank are None. Source fields are added so every hit
    can be traced back to its page / timestamp / message.
    """
    t0 = time.perf_counter()

    # 1. Filter first: only chunks from conversations this query may see.
    allowed = set(query["authorized_conversation_ids"])
    keep = [i for i, c in enumerate(chunks) if c["conversation_id"] in allowed]

    # 2. Same settings as the chunks, so dot product = cosine.
    q_vec = model.encode(query_prefix + query["text"], normalize_embeddings=True)

    # 3. One score per allowed chunk. chunk_vecs[keep] copies the matrix (~19 ms at 10k),
    #    so skip it when the filter keeps everything.
    allowed_vecs = chunk_vecs if len(keep) == len(chunks) else chunk_vecs[keep]
    scores = allowed_vecs @ q_vec

    # 4. `order` holds positions inside `keep`, not inside `chunks`.
    order = np.argsort(-scores)[:k]

    t_ms = round((time.perf_counter() - t0) * 1000, 2)

    rows = []
    for rank, pos in enumerate(order, start=1):
        chunk = chunks[keep[pos]]
        rows.append(
            {
                "run_id": run_id,
                "query_id": query["query_id"],
                "method": "dense",
                "rank": rank,
                "chunk_id": chunk["chunk_id"],
                "score": float(scores[pos]),  # numpy float can't go into json.dumps
                "candidate_rank": None,
                "t_candidate": t_ms,
                "t_rerank": None,
                "t_total": t_ms,
                "conversation_id": chunk["conversation_id"],
                "source_type": chunk["source_type"],
                "source_id": chunk["source_id"],
                "location": chunk["location"],
                "text": chunk["text"],
            }
        )
    return rows


def cached_chunk_vecs(model, key, dataset, chunks, prefix):
    """Embed once per (model, revision, dataset); later runs load the .npy (data/ is gitignored)."""
    rev = MODELS[key]["revision"][:7]
    path = DENSE / "data" / "vecs" / f"{key}_{rev}_seq{MAX_SEQ_LENGTH}_{dataset}.npy"
    meta = path.with_suffix(".json")  # keeps the embedding time, so cached runs still report it
    if path.exists() and meta.exists():
        vecs = np.load(path).astype(np.float32)
        if len(vecs) == len(chunks):
            return vecs, json.loads(meta.read_text())["embed_s"]
        print(f"stale cache {path.name}: {len(vecs)} vecs for {len(chunks)} chunks, re-embedding")
    t0 = time.perf_counter()
    vecs = embed_chunks(model, chunks, prefix)
    seconds = time.perf_counter() - t0
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, vecs)
    meta.write_text(json.dumps({"embed_s": round(seconds, 1)}))
    return vecs, seconds


def main(key="bge-m3", dataset="toy", k="5"):
    """python search_numpy.py [model key from config.MODELS] [toy|chat_10000] [k]"""
    k = int(k)
    m = MODELS[key]
    run_id = f"dense_{key}_{m['revision'][:7]}"
    chunks, queries, _qrels = load_dataset(dataset)

    torch.cuda.reset_peak_memory_stats()
    model = load_model(key)
    chunk_vecs, embed_s = cached_chunk_vecs(model, key, dataset, chunks, m["passage_prefix"])
    print(f"{key}: chunk_vecs {chunk_vecs.shape}, embedding took {embed_s:.1f}s")

    out = DENSE / "runs" / f"{dataset}_{key}_top{k}.jsonl"
    out.parent.mkdir(exist_ok=True)
    times = []
    with open(out, "w", encoding="utf-8") as f:
        for query in queries:
            rows = search(model, query, chunks, chunk_vecs, k, run_id, m["query_prefix"])
            times.append(rows[0]["t_total"] if rows else 0.0)
            for row in rows:  # one line per result row
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    warm = times[1:] or times  # first query pays GPU warm-up
    settings = {
        "run_id": run_id, "model": m["id"], "revision": m["revision"], "dataset": dataset,
        "k": k, "dtype": "fp16", "max_seq_length": MAX_SEQ_LENGTH,
        "query_prefix": m["query_prefix"], "passage_prefix": m["passage_prefix"],
        "n_chunks": len(chunks), "n_queries": len(queries), "dims": int(chunk_vecs.shape[1]),
        "embed_chunks_s": round(embed_s, 1),
        "query_ms_p50": round(statistics.median(warm), 1),
        "query_ms_p95": round(float(np.percentile(warm, 95)), 1),
        "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2),
        "gpu": torch.cuda.get_device_name(0), "os": platform.platform(), "date": str(date.today()),
    }
    out.with_suffix(".settings.json").write_text(json.dumps(settings, indent=1), encoding="utf-8")
    print(f"Wrote {len(queries)} queries to {out.name}; p50 {settings['query_ms_p50']} ms, "
          f"peak VRAM {settings['peak_vram_gb']} GB")


if __name__ == "__main__":
    main(*sys.argv[1:])
