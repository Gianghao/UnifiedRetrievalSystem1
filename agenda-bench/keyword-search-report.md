# Keyword search in the app: numbers and missing accents (Thiện)

Covers requests 3.1 (`20` and `hai mươi` must match) and 3.2 (questions typed without accents).
Synthetic data, so the numbers show differences between versions, not final accuracy.

## Result

One conversation, 10,032 messages, 146 questions, 26 Dec 2026. Each row adds one fix to the row above.

| Version | Recall@10, all (146) | No accents (16) | Numbers (16) | Numbers, right message first |
|---|---|---|---|---|
| Before | 0.034 | 0.000 | 0.000 | 0.000 |
| Match any word, rank with BM25 | 0.767 | 0.125 | 0.750 | 0.688 |
| + numbers | 0.781 | 0.125 | 0.875 | 0.812 |
| **+ accents (app now)** | **0.856** | **0.750** | **0.938** | **0.875** |

- **Before** needed every word of the question to be in the message, so full questions found almost nothing. Dense search hid this.
- **Numbers:** number words are also stored as digits, for search only. This matters for audio: on 20 clean clips PhoWhisper and Zipformer wrote numbers as words, while the Whisper models mostly wrote digits.
- **Accents:** a question without accents is compared with accent-free text. An accented question is compared as typed.
- No other question type lost recall when numbers and accents were added.

## BM25 three ways, same search text

| Method | Recall@10 | p50 / p95 | Same first result as brute force |
|---|---|---|---|
| Brute force (used in the app) | 0.856 | 69.8 / 191.1 ms | baseline |
| GIN + BM25 | 0.856 | 21.6 / 30.7 ms | 145 / 146 |
| pg_textsearch | 0.863 | 1.6 / 4.4 ms | 142 / 146 |

The app uses brute force because it needs no extension and a chat is small: about 10-20 ms for 1,000 messages, 0.1-0.2 s
for 10,000 and 1-2 s for 100,000. The indexed methods here search one conversation only; they were not tested with many
conversations in one index.

## Why choose by question instead of removing all accents

BM25 on the chat dataset, 1M chunks, 130 questions, from a one-off Python script that was not kept. Recall@10:

| Option | All | No accents (16) |
|---|---|---|
| Keep accents | 0.715 | 0.062 |
| Remove all accents | 0.692 | 1.000 |
| Index both spellings together | 0.769 | 1.000 |
| Fuse both lists with RRF | 0.746 | 0.812 |
| Compare without accents if the question or the message has none | 0.723 | 1.000 |
| **Choose by question** | **0.800** | 0.750 |

## Limits

- An accented question can miss a message typed without accents: 4 of the 16 no-accent questions. If a reranker is added,
  fusing both lists put all 16 answers in its top 50.
- Not read as numbers: `20tr`, `2 triệu rưỡi`, and `năm` alone, because it also means "year".
- The 16 number questions were written by the author of the number rules, so expect lower scores on real chats.
- Only keyword search changed. Dense search is still weak on questions without accents. The full hybrid result was not measured.

## Setup

`chat_dataset.py` (seed 11) plus 16 number messages, each with a decoy that differs only in the number. BM25 k1 1.2, b 0.75,
Postgres 17.12, pg_textsearch 1.5.1, Apple M4. The script runs the app's own query and migration `005_keyword_search.sql`.
Latency by chat size was measured on the app's tables in Postgres 16.

```sh
python agenda-bench/keyword_search_bench.py 10000 > agenda-bench/keyword_search_result_10k.json
```
