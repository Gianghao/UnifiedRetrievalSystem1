# Evaluation protocol: retrieval under degraded audio

**Owner:** Xuân Ngân · **Version:** v0 draft, 3 Dec 2026 · **Status:** for team agreement at the Thu 3 Dec 9 PM check

This is the single evaluation protocol for the 9 Dec presentation. It extends
the existing 5-strategy text benchmark (`agenda-bench/`) and does not replace it.

## 1. Question and hypotheses

How well does one retrieval pipeline find evidence in messages, PDFs, audio and
video when the audio is degraded, and which stage (ASR model, retriever,
reranker) limits the damage best? Hypotheses A1–A5 and their "counts against"
rules are in the 6-day plan. A5 is judged only against the targets in section 5.

## 2. What is held fixed, what changes

| Fixed in every run | Changes |
|---|---|
| Question file, gold labels, chunking (30 s windows, 10 s overlap), top-50 candidates, top-10 final, hardware per tier | Audio condition (C0–C5), ASR model, retriever, reranker on/off |

Strategy names follow `agenda-bench/strategies_bench.py`: `bm25`, `dense`,
`dense50_rerank10`, `hybrid_rrf`, `hybrid_rrf50_rerank10`.

## 3. Questions and gold labels

- About 30–40 answerable questions (2 per clip) plus 5 unanswerable.
  The clips are Tài's ViVoice set (`VV34-*`, 45–80 s, one speaker each); each question
  asks for one fact (name, number, code, date, other) taken from the clip's `reference_text`,
  which is also the reference transcript for WER.
- **Gold = `source_id` + `[start_seconds, end_seconds]`**, never a chunk ID, because chunk
  IDs change between conditions and ASR models.
- Gold window = the span of the script in which the fact is spoken, taken from
  the clean (C0) recording and checked by listening. Only scripts that contain
  the fact count as the right recording.
- Every question records `fact_type` (name / number / code / date) so critical-term
  analysis (A3) can be split by type.
- Second reviewer (Hao) checks 10 questions; disagreements and the rule used to
  resolve them go in `eval/questions/review_log.md`.
- File: `eval/questions/questions_v1.jsonl`, one JSON object per line (schema in section 7).
  It is frozen on Fri 4 Dec 9 PM. After the freeze, a change needs a new
  version number and a re-run of every affected result.

## 4. Metrics (unit and denominator)

| Metric | Unit | Denominator |
|---|---|---|
| Hit@10 / Recall@10 | query | answerable queries. A hit is a top-10 chunk from the gold `source_id` whose `[start_seconds, end_seconds]` overlaps the gold window by at least 1 s. One gold per query, so Recall@10 = Complete Evidence@10. |
| MRR@10, nDCG@10 | query | answerable queries; rank of the first hit; binary relevance |
| Candidate recall@50 | query | answerable queries; same hit rule on the top-50 candidates. Tells whether the reranker had anything to fix. |
| Citation accuracy | query | answerable queries that have a hit. Correct if the **top-1** returned timestamp overlaps the gold window. A second variant uses any of the top-10. |
| Unanswerable handling | query | unanswerable queries; reported separately, never mixed into Recall. Metric: share of queries where the top-1 reranker score is under a threshold chosen on the clean set only. |
| WER, critical-term error rate | token | Tài's rule: lowercase, no punctuation, syllables as units. Critical term = planted name, number, code or date. |
| p50 / p95 latency | ms per query | all queries, after a discarded warm-up; 5 repeats per query |
| Peak RAM / VRAM, disk, model size | MB / GB | per component, measured by the shared harness |

Noise rule for slides: with about 35 questions, one query is about 3 points of
Recall@10. A difference of 1–2 queries is reported as noise. Report counts
(for example "27/35") next to percentages.

## 5. Machine tiers and A5 targets

| Tier | Machine | Role |
|---|---|---|
| T1 | Laptop, CPU only (record CPU, cores, RAM) | The "normal laptop" the A5 claim is about |
| T2 | Apple M-series (record chip, unified RAM) | Optional if a team laptop is free; reported separately |
| T3 | Colab L4 | Upper bound and the tier Thiện's 1M results already use |

**Proposed A5 targets (to be agreed today; the first two are numbers I am choosing, not measured):**

| Target | T1 | T3 |
|---|---|---|
| Query p95, retrieval only (BM25 or hybrid, no reranker) | under 1 s | under 0.5 s |
| Query p95, with reranker over 50 candidates | under 3 s | under 1 s (Thiện measured about 395 ms at 1M) |
| ASR speed | real-time factor at most 1.0 (1 s of compute per 1 s of audio) for at least one config | at most 0.25 |
| Peak RAM, whole stack on T1 | at most 8 GB | n/a |
| Model disk, whole stack | at most 10 GB | n/a |

A5 holds if at least one ASR + retriever (+ reranker) configuration meets all T1
rows **and** its clean-vs-worst Recall@10 drop is reported. It counts against
A5 if no configuration meets them. Hao confirms or changes these numbers at the check.

## 6. Resource measurement

One harness reports, per component and tier: wall time, peak RAM (process RSS),
peak VRAM (`torch.cuda.max_memory_allocated`), on-disk size, index build time.
Query latency is measured with the same procedure as `agenda-bench/strategies_bench.py`
(`pct()`: p50 and p95), so numbers stay comparable with the 20 Nov report.

## 7. Handoff formats (so Sunday needs no conversion)

**Question line** (`eval/questions/questions_v1.jsonl`):
```json
{"query_id": "q001", "query": "...", "answerable": true, "fact_type": "code",
 "gold": {"source_id": "script_03", "start_seconds": 12.0, "end_seconds": 31.5},
 "script_id": "script_03", "reviewer": null}
```
Unanswerable: `"answerable": false, "gold": null`.

**Result file** (`results/<name>/<condition>_<asr>_<method>.jsonl` plus one
`.settings.json` with model, hardware, date): one JSON row per returned result,
using the field names already agreed in `agenda-preparation.md` and used by
Quân's `retrieval/dense/search_numpy.py`:
`run_id, query_id, method, rank, chunk_id, score, candidate_rank, t_candidate, t_rerank, t_total`
(times in ms). For audio and video, each row **also** carries `source_id`,
`start_seconds`, `end_seconds` (the chunk's span in the original recording).
Rows with rank 1–10 are the final list; keep candidate rows up to 50 when
available so candidate recall@50 can be scored. `query_id` must match the
question file. Time is in seconds from the start of the original recording, as
in Tài's transcript JSON.
The scorer is `eval/score.py` (Fri); everyone's numbers are re-computed with it on Sun.

## 8. Limits to state on the slides

About 35 questions and one speaker set is a pilot. Speech is scripted, the chat
background is synthetic, and the questions have one gold window each.
Conclusions are exploratory.
