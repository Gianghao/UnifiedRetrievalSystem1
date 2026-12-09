"""BM25 run on the audio knowledge base, written in the team's run-file format (CPU only, no model download).

python -I eval/run_bm25.py <transcript dir> <questions.jsonl> <out dir> [--condition C0] [--asr whisper-small]

Knowledge base = Tài's transcripts chunked into 30 s windows with 10 s overlap (protocol section 2)
               + Thiện's synthetic chat corpus, chat_dataset.build(10000), as distractors.
Two text versions of the audio:
  asr      : the ASR transcript as Tài delivered it
  perfect  : the reference text placed on the same segment timings ("perfect ASR" upper bound;
             each reference syllable goes to the segment of the ASR syllable it aligns to)
Two BM25 tokenisations: accented (lowercase) and folded (lowercase + diacritics removed, like
Thiện's simple_unaccent config). BM25 here is rank_bm25 Okapi (k1=1.2, b=0.75), not pg_textsearch,
so absolute numbers can differ a little from Thiện's Postgres runs.
"""
import argparse
import difflib
import glob
import json
import os
import re
import sys
import time
import unicodedata

from rank_bm25 import BM25Okapi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "agenda-bench"))
import chat_dataset  # noqa: E402

WIN, STEP = 30.0, 20.0          # 30 s windows, 10 s overlap
TOP_K, CAND_K = 10, 50


def syl(s):
    return re.sub(r"[^\w\s]", " ", unicodedata.normalize("NFC", s).lower()).split()


def fold(tokens):
    return [chat_dataset.nd(t) for t in tokens]


def perfect_segments(asr, ref_text):
    """Reference syllables placed on the ASR segment timings."""
    hyp, owner = [], []
    for k, s in enumerate(asr["segments"]):
        for t in syl(s["text"]):
            hyp.append(t)
            owner.append(k)
    ref = syl(ref_text)
    r2h = {}
    for a, b, n in difflib.SequenceMatcher(None, ref, hyp, autojunk=False).get_matching_blocks():
        for j in range(n):
            r2h[a + j] = b + j
    out = [[] for _ in asr["segments"]]
    last = 0
    for i, t in enumerate(ref):
        if i in r2h:            # unmatched syllables stay with the previous matched syllable's segment
            last = owner[r2h[i]]
        out[last].append(t)
    return [dict(s, text=" ".join(w)) for s, w in zip(asr["segments"], out)]


def chunk(source_id, segments, duration):
    chunks, seen, ws = [], set(), 0.0
    while ws < duration:
        inside = [s for s in segments if ws <= (s["start_seconds"] + s["end_seconds"]) / 2 < ws + WIN]
        key = tuple(s["segment_id"] for s in inside)
        if inside and key not in seen:
            seen.add(key)
            chunks.append({"chunk_id": f"{source_id}:{len(chunks):03d}", "source_id": source_id,
                           "start_seconds": inside[0]["start_seconds"], "end_seconds": inside[-1]["end_seconds"],
                           "text": " ".join(s["text"] for s in inside)})
        ws += STEP
    return chunks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("transcripts")
    ap.add_argument("questions")
    ap.add_argument("out")
    ap.add_argument("--condition", default="C0")
    ap.add_argument("--asr", default="whisper-small")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    manifest = {e["source_id"]: e for e in json.load(open(os.path.join(a.transcripts, "manifest.json"), encoding="utf-8"))}
    files = sorted(glob.glob(os.path.join(a.transcripts, f"*_{a.condition}_*.json")))
    questions = [json.loads(line) for line in open(a.questions, encoding="utf-8") if line.strip()]
    t0 = time.perf_counter()
    chat, _ = chat_dataset.build(10000)
    chat_chunks = [{"chunk_id": f"chat:{i}", "source_id": "chat", "start_seconds": None, "end_seconds": None, "text": t}
                   for i, t in enumerate(chat)]
    print(f"chat corpus: {len(chat_chunks)} chunks ({time.perf_counter() - t0:.1f} s)", file=sys.stderr)

    for text_version in ("asr", "perfect"):
        audio = []
        for f in files:
            asr = json.load(open(f, encoding="utf-8"))
            sid = asr["source_id"]
            segs = asr["segments"] if text_version == "asr" else perfect_segments(asr, manifest[sid]["reference_text"])
            audio += chunk(sid, segs, asr["duration_seconds"])
        kb = audio + chat_chunks
        for tok_name, tok in (("accented", syl), ("folded", lambda s: fold(syl(s)))):
            t = time.perf_counter()
            bm = BM25Okapi([tok(c["text"]) for c in kb], k1=1.2, b=0.75)
            build_s = time.perf_counter() - t
            asr_label = a.asr if text_version == "asr" else "perfect"
            method = f"bm25_{tok_name}"
            run_id = f"{a.condition}_{asr_label}_{method}"
            lat = []
            path = os.path.join(a.out, f"{run_id}.jsonl")
            with open(path, "w", encoding="utf-8") as fh:
                for q in questions:
                    t = time.perf_counter()
                    scores = bm.get_scores(tok(q["query"]))
                    order = sorted(range(len(kb)), key=lambda i: -scores[i])[:CAND_K]
                    lat.append(time.perf_counter() - t)
                    for r, i in enumerate(order, 1):
                        c = kb[i]
                        fh.write(json.dumps({"run_id": run_id, "query_id": q["query_id"], "method": method,
                                             "rank": r if r <= TOP_K else None, "candidate_rank": r,
                                             "chunk_id": c["chunk_id"], "score": round(float(scores[i]), 4),
                                             "source_id": c["source_id"], "start_seconds": c["start_seconds"],
                                             "end_seconds": c["end_seconds"]}, ensure_ascii=False) + "\n")
            lat.sort()
            settings = {"run_id": run_id, "condition": a.condition, "asr": asr_label, "method": method,
                        "bm25": "rank_bm25 BM25Okapi k1=1.2 b=0.75", "kb_chunks": len(kb), "audio_chunks": len(audio),
                        "audio_sources": len(files), "chat_chunks": len(chat_chunks), "chunking": "30 s windows, 10 s overlap",
                        "index_build_s": round(build_s, 2),
                        "query_p50_ms": round(lat[len(lat) // 2] * 1000, 1),
                        "query_p95_ms": round(lat[min(len(lat) - 1, round(0.95 * (len(lat) - 1)))] * 1000, 1),
                        "hardware": "Claude cloud workspace, 2 vCPU, 7 GB RAM, no GPU (not one of T1-T3)",
                        "date": time.strftime("%Y-%m-%d")}
            json.dump(settings, open(path.replace(".jsonl", ".settings.json"), "w"), indent=1)
            print(f"{run_id}: {len(kb)} chunks ({len(audio)} audio), p95 {settings['query_p95_ms']} ms", file=sys.stderr)


if __name__ == "__main__":
    main()
