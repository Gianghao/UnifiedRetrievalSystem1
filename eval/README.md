# Evaluation (owner: Xuân Ngân)

Protocol: [docs/evaluation/audio-robustness-protocol.md](../docs/evaluation/audio-robustness-protocol.md)

| File | What it is |
|---|---|
| `questions/questions_v1_draft.jsonl` | 36 answerable questions (2 per ViVoice clip, 18 clips) + 5 unanswerable. **Draft**: gold windows are provisional (aligned from the C0 ASR, not yet listened to); not frozen. |
| `questions/build_draft.py` | Rebuilds the draft from Tài's `manifest.json` + C0 transcripts. `match_ratio` < 0.6 = check those gold windows first. |
| `score.py` | The one scorer. Everyone's run files are re-scored with it. |
| `test_score.py` | Hand-worked example; `python -I eval/test_score.py` must pass. |
| `run_bm25.py` | CPU-only BM25 baseline on the knowledge base (transcript chunks + chat 10k), in the team run-file format. |

## Run

```bash
pip install rank_bm25
python -I eval/run_bm25.py <dir with manifest.json + *_C0_*.json> eval/questions/questions_v1_draft.jsonl results/ngan --condition C0
python -I eval/score.py eval/questions/questions_v1_draft.jsonl results/ngan/*.jsonl > results/ngan/scores.json
```

To score your own runs (Thiện, Quân): write one JSON row per result with
`run_id, query_id, method, rank, candidate_rank, chunk_id, score, source_id, start_seconds, end_seconds`
(chat chunks: `source_id` = `"chat"`, times `null`), then pass the file to `score.py`.

## First results (5 Dec, C0 only, BM25 only)

Knowledge base: 18 ViVoice clips (56 audio chunks, 30 s windows, 10 s overlap) + `chat_dataset.build(10000)`.
Hardware: Claude cloud workspace, 2 vCPU, no GPU — **not** one of the protocol tiers, so the latency is indicative only.

| Text of the audio | BM25 tokens | Hits@10 | R@10 | MRR@10 | Citation top-1 (given hit) |
|---|---|---|---|---|---|
| Reference text ("perfect ASR") | accented | 36/36 | 1.000 | 0.972 | 0.944 |
| Reference text ("perfect ASR") | folded | 36/36 | 1.000 | 0.968 | 0.944 |
| Whisper-small C0 | accented | 33/36 | 0.917 | 0.774 | 0.788 |
| Whisper-small C0 | folded | 34/36 | 0.944 | 0.859 | 0.882 |

Read with care: one query = 2.8 points of R@10; gold windows are provisional; the chat
distractors are a different domain (chat slang vs news/literature), so R@10 is close to the ceiling
and MRR / citation are the more informative columns. Even on clean audio, whisper-small already
costs 2–3 queries and about 0.1–0.2 MRR; the misses are names and folk terms (e.g. "Tiếng đàn bầu
réo rắt" was transcribed "Tiền đàn bầu rèo bắt").
