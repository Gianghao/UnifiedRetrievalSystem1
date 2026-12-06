"""Dense runs on the audio-robustness benchmark, in Ngan's run-file format (docs/evaluation/audio-robustness-protocol.md).

python run_audio.py [model ...]          (default: every model in config.MODELS)

Knowledge base per run = one condition x one ASR model's transcripts (results/tai/runs), chunked with
Ngan's eval/run_bm25.chunk (30 s windows, 10 s overlap), + the 10k chat corpus as distractors.
Plus one upper bound per model: reference text on the C0 whisper-small timings (eval/run_bm25.perfect_segments),
the same "C0_perfect" Ngan's BM25 runs use.
Writes results/quan/<condition>_<asr>_dense_<model>.jsonl (top 50: rank 1-10 + candidate_rank 1-50) + .settings.json.
Score with: python -I eval/score.py eval/questions/questions_v1_draft.jsonl results/quan/*.jsonl
"""

import json
import platform
import statistics
import sys
import time
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import torch

from config import MODELS
from fixtures.load_data import load_chunks
from search_numpy import MAX_SEQ_LENGTH, cached_chunk_vecs, embed_chunks, load_model

DENSE = Path(__file__).resolve().parent
REPO = DENSE.parents[1]
sys.path.insert(0, str(REPO / "eval"))
from run_bm25 import chunk, perfect_segments  # noqa: E402  Ngan's chunking, so every method sees the same chunks

TRANSCRIPTS = REPO / "results" / "tai" / "runs"
QUESTIONS = REPO / "eval" / "questions" / "questions_v1_draft.jsonl"
MANIFEST = DENSE / "data" / "vv34_manifest.json"  # from Tai's ViVoice34 zip (reference_text for the upper bound)
OUT = REPO / "results" / "quan"
TOP_K, CAND_K = 10, 50


def knowledge_bases():
    """{(condition, asr): [audio chunk dicts]} for every transcript set, plus ("C0", "perfect")."""
    groups = defaultdict(list)
    for f in sorted(TRANSCRIPTS.glob("*/*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        groups[(doc["condition"], f.stem.split("_", 2)[2])].append(doc)  # VV34-0000_C2_whisper-small
    manifest = {m["source_id"]: m for m in json.loads(MANIFEST.read_text(encoding="utf-8"))}
    kbs = {}
    for (cond, asr), docs in sorted(groups.items()):
        kbs[(cond, asr)] = [c for d in docs for c in chunk(d["source_id"], d["segments"], d["duration_seconds"])]
    kbs[("C0", "perfect")] = [
        c for d in groups[("C0", "whisper-small")]
        for c in chunk(d["source_id"], perfect_segments(d, manifest[d["source_id"]]["reference_text"]),
                       d["duration_seconds"])]
    return kbs


def run_model(key, kbs, questions, chat_chunks):
    m = MODELS[key]
    torch.cuda.reset_peak_memory_stats()
    model = load_model(key)
    chat_vecs, chat_embed_s = cached_chunk_vecs(model, key, "chat_10000", chat_chunks, m["passage_prefix"])
    chat_rows = [{"chunk_id": f"chat:{i}", "source_id": "chat", "start_seconds": None, "end_seconds": None}
                 for i in range(len(chat_chunks))]
    method = f"dense_{key}"

    for (cond, asr), audio in kbs.items():
        t0 = time.perf_counter()
        audio_vecs = embed_chunks(model, audio, m["passage_prefix"])
        audio_embed_s = time.perf_counter() - t0
        vecs = np.vstack([audio_vecs, chat_vecs])
        kb = audio + chat_rows
        run_id = f"{cond}_{asr}_{method}"
        path = OUT / f"{run_id}.jsonl"
        times = []
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            for q in questions:
                t = time.perf_counter()
                q_vec = model.encode(m["query_prefix"] + q["query"], normalize_embeddings=True)
                scores = vecs @ q_vec.astype(np.float32)
                order = np.argsort(-scores)[:CAND_K]
                ms = round((time.perf_counter() - t) * 1000, 2)
                times.append(ms)
                for r, i in enumerate(order, 1):
                    c = kb[i]
                    f.write(json.dumps({
                        "run_id": run_id, "query_id": q["query_id"], "method": method,
                        "rank": r if r <= TOP_K else None, "candidate_rank": r,
                        "chunk_id": c["chunk_id"], "score": round(float(scores[i]), 4),
                        "source_id": c["source_id"], "start_seconds": c["start_seconds"],
                        "end_seconds": c["end_seconds"],
                        "t_candidate": ms, "t_rerank": None, "t_total": ms}, ensure_ascii=False) + "\n")
        warm = times[1:]  # first query pays warm-up
        (OUT / f"{run_id}.settings.json").write_text(json.dumps({
            "run_id": run_id, "condition": cond, "asr": asr, "method": method,
            "model": m["id"], "revision": m["revision"], "dtype": "fp16", "max_seq_length": MAX_SEQ_LENGTH,
            "query_prefix": m["query_prefix"], "passage_prefix": m["passage_prefix"],
            "search": "exact cosine (normalised dot product), numpy", "top_k": TOP_K, "candidate_k": CAND_K,
            "chunking": "30 s windows, 10 s overlap (eval/run_bm25.chunk)",
            "kb_chunks": len(kb), "audio_chunks": len(audio), "chat_chunks": len(chat_rows),
            "questions": str(QUESTIONS.relative_to(REPO)).replace("\\", "/"),
            "embed_chat_s": round(chat_embed_s, 1), "embed_audio_s": round(audio_embed_s, 2),
            "query_p50_ms": round(statistics.median(warm), 1),
            "query_p95_ms": round(float(np.percentile(warm, 95)), 1),
            "peak_vram_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2),
            "hardware": f"{torch.cuda.get_device_name(0)} 8 GB laptop, {platform.platform()}",
            "date": str(date.today()),
        }, indent=1), encoding="utf-8")
    print(f"{key}: {len(kbs)} runs written", flush=True)


def main(*models):
    OUT.mkdir(parents=True, exist_ok=True)
    questions = [json.loads(line) for line in open(QUESTIONS, encoding="utf-8") if line.strip()]
    chat_chunks = load_chunks(DENSE / "data" / "chat_10000" / "chunks.jsonl")  # = chat_dataset.build(10000), seed 11
    kbs = knowledge_bases()
    print(f"{len(questions)} questions, {len(kbs)} knowledge bases "
          f"({min(map(len, kbs.values()))}-{max(map(len, kbs.values()))} audio chunks each)", flush=True)
    for key in models or MODELS:
        run_model(key, kbs, questions, chat_chunks)


if __name__ == "__main__":
    main(*sys.argv[1:])
