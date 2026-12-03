# Dense retrieval lab log

One entry per step: date, what I ran, what I predicted, what I saw.

## 2026-11-19 · Step 0
- Ran: check_gpu.py with the venv (Python 3.11.8)
- Saw: torch 2.11.0+cu128, CUDA 12.8, GPU True, RTX 5060 Laptop 8 GB; a test matmul on cuda works ✅

## 2026-11-19 · Step 1
- Ran: vector.py
- Predicted: _(fill in)_
- Saw: note example 0.96 / 0.00 ✅. Unnormalised q=[1,0]: dot ranks b first (10 vs 2), cosine ranks c first (0.999 vs 0.707). After normalising, both rank c first.
- Why: dot = cosine × |a| × |b|, so long vectors win on dot. With every length = 1, dot equals cosine.
- Bug caught: `x / la * lb` multiplies by lb. It's hidden on unit-length examples.

## 2026-11-19 · Step 2
- Ran: first_embeddings.py, BAAI/bge-m3 @ 5617a9f61b028005a4858fdac845db406aefb181, normalised, GPU
- Predicted: _(fill in)_
- Saw: shape (8, 1024), all lengths 1.0 ✅
- Win (paraphrase): "How does the robot move?" → top 4 are all the robot-movement sentences (0.82–0.72), far above the rest (≤ 0.44).
- Win (cross-lingual): a Vietnamese battery question → the English battery sentence ranked first (0.63).
- Fail (exact code): "What causes ERR_4012?" → ERR_4021 ranked first with 0.64, well above everything else. Dense retrieval sees lookalike codes as "the same"; BM25 would not match 4012 to 4021.
- Note: unrelated sentences still score 0.31–0.44, so scores are only useful for ranking, never as "% relevant".

## 2026-11-21 · Step 3 (partial: corpus waits on team data)
- Ran: fixtures/load_data.py on 3 chunks, 4 queries, 5 qrels
- Predicted (top-5 hits out of 10 queries): _(fill in before Step 4 runs)_
- Saw: chunk checks fire with clear messages. Removing `location` gives "Line 3: Missing fields: {'location'}"; a repeated row gives "Line 4: Duplicate chunk_id".
- Bug caught: qrels.tsv has Windows "\r\n" endings, and `rstrip("\n")` left "\r" on every chunk_id, so no qrel could ever match. Now uses `strip()`.
- Added: validate_qrels(). It now stops on q_003 → msg_error_c00, which is missing. q_004 → pdf_test_p08_c00 is missing too. Add both chunks when the corpus grows.
- Surprise: a wrong answer key doesn't crash anything on its own; it would just make recall quietly lower.

## 2026-11-21 · Step 4 (first try, 3-chunk corpus)
- For q_001 ("How does the robot move?") these two chunk come first:
  + 0.815  [1] The robot moves using two independent motors.
  + 0.775  [0] The robot uses differential drive.

## 2026-11-29 · Step 4 (done)
- Ran: search_numpy.py on the full toy set (39 chunks, 10 queries, k=5), BAAI/bge-m3 @ 5617a9f, normalised, GPU, HF_HUB_OFFLINE=1 (cached model). Then pytest -v: 7 passed in 6.5 s, model loaded once by the session fixture in tests/conftest.py.
- Predicted: _(not written before the run, so I can't count it as a prediction. Write predictions first next time.)_
- Saw: 10/10 queries have at least one correct chunk in the top 5; the correct chunk is top-1 for 9/10.
  + Miss at top-1: q_009 (Vietnamese "Robot chạy được bao lâu sau mỗi lần sạc pin?"). The video battery chunk came first at 0.623; the correct pdf_robot_p06_c00 came second at 0.609. That's close, but the top-1 is wrong.
  + Partial recall: q_002 "What middleware version is used?" found msg_navigation_c00 but not audio_meeting_t0455_c00 (1 of 2). Scores are low and flat (0.508 → 0.443), so dense isn't sure here.
  + q_001 found all 3 relevant chunks, but at ranks 1, 2 and 5.
- Win (exact code): q_003 "What does ERR_4012 mean?" put msg_error_c00 first (0.676), and the lookalike ERR_4021 came 3rd (0.569). In Step 2, with no other context around it, the lookalike ranked first; here the correct chunk's extra words carried it.
- Win (auth): conv_B holds a perfect q_001 answer and its own ERR_4012 meaning. Neither appeared, because the filter runs before the top-k. A test covers this.
- Latency: 15–22 ms per query, including query encoding. The first query took 64 ms (GPU warm-up), so drop the first run when reporting p50/p95.
- Format change: search() now returns flat rows, one per result. The fields follow Thiện's proposal (run_id, query_id, method, rank, chunk_id, score, candidate_rank, t_candidate, t_rerank, t_total, in ms), plus source fields. Location keys follow Tai's tools (start_seconds/end_seconds). runs/toy_top5.jsonl = 50 rows.
- Bug caught: embed_chunks passed the whole chunk dict to model.encode(). sentence-transformers read it as a "multimodal" input and raised ValueError on the extra keys. Fix: encode [c["text"] ...] in one batched call, which also returns an ndarray instead of a list.
- Caveat: 39 chunks is far too small to judge quality. 9/10 top-1 mostly says the toy set is easy. Next is a real metric (Step 5), then the 10k chat set.

## 2026-12-03 · Step 5 (metrics.py)
- Decision: a query with no relevant chunks raises ValueError in BOTH recall_at_k and reciprocal_rank. Returning 0.0 would silently pull MRR down (16 of 146 chat queries are unanswerable). evaluate.py must skip them and report how many it skipped.
- Decision: duplicates in the retrieved list count once (set intersection), so recall can't go above 1.0.
- Bug caught in review: reciprocal_rank first returned 0.0 for an empty answer set, unlike recall, so the two disagreed.
- Checked: python metrics.py → 11/11 practice cases; pytest tests/test_metrics.py → 8 passed.

## 2026-12-03 · Step 5 done + 4 models on chat 10k (Day 1 of the 6-day plan)
- Ran: search_numpy.py for bge-m3, e5-large, e5-small, vi-embedding on data/chat_10000 (10000 chunks, 146 queries, 130 answerable), k=10, fp16, max_seq_length 512 (same as Thien), one process per model. Then evaluate.py on all 4 run files.
- Check: toy run gives Recall@5 0.950 and MRR 0.950, matching the hand calculation.
- Check vs Thien: our bge-m3 gold rank equals his `rank.dense` on 129/130 queries. The one difference is cq_102 (vague_context): his rank 10, ours 11+, likely fp16 tie order. Our R@10 is 0.762 vs his 0.769 (that one query); MRR is 0.670 for both.
- Saw (R@10 / MRR@10 over all 130): e5-large 0.846/0.746 > e5-small 0.808/0.698 > vi-embedding 0.777/0.678 > bge-m3 0.762/0.670. One query = 0.77 points.
- Surprise: e5-large beats bge-m3 by about 11 queries, mostly vague_context (15/16 vs 9/16). The light e5-small also beats bge-m3 (+6 queries) and is the only model to get every long_chunk_fact (16/16).
- Surprise: the Vietnamese-tuned model is only about 2 queries better than its base bge-m3, which is noise.
- Fail: no_diacritics is near zero for every model (at best 3/16). Dense models don't fold accents, so this needs Thien's accent folding or hybrid.
- Fail: correction R@10 is 1.0 for every model but MRR is only 0.52–0.69, because the stale message often ranks above the correction.
- Bug caught: vectors came out of the fp16 model as fp16, and numpy fp16 matmul is very slow (p50 124 ms). Fix: cast vectors to float32.
- Bug caught: chunk_vecs[keep] copied the 10k matrix on every query (~19 ms). Fix: skip the copy when the filter keeps every chunk.
- Latency on the laptop: query p50 48 ms for the 1024-dim models and 31 ms for e5-small, mostly query encoding (~42 ms). The numbers are noisy (GPU clocks), so the proper latency runs are Saturday's job.
