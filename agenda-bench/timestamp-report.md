# Do citations of recordings jump to the right second? (Thiện)

Covers request 3.3: there was no test showing that our timestamps work. Synthetic speech, so the numbers compare
versions. They are not final accuracy on real recordings.

## Why the existing score could not show it

The shared scorer accepts any 30 s window that overlaps the answer by 1 s, on clips of 45-80 s. On the 36 draft questions
(`eval/questions/questions_v1_draft.jsonl`), a **random** window of the right clip passes 62% of the time, and always
answering with the first 30 s passes 72%. A good score there says little about timestamps.

## The new test

Twelve invented recordings, 50 questions. A synthetic voice reads each sentence, so its start is known exactly. They cover
a silent start, long pauses, non-stop speech, background noise and fast speech. The app's own transcriber runs on them.

A jump is **good** when playback starts at most 5 s before the answer sentence and at most 1 s after its start.
This rule was set before scoring. Six recordings were used to choose the split lengths. The other six were written after
the code was fixed and before any scoring (**new**).

## Result: jump to the segment that holds the answer

| Version | Good jumps, all (50) | New recordings (26) | Median distance | Worst |
|---|---|---|---|---|
| Always start at 0:00 | 3 | 1 | 22.7 s | 73.2 s |
| Before | 19 | 8 | 9.1 s | 26.1 s |
| **After (app now)** | **49** | **26** | **0.2 s** | **4.6 s** |

Before, 4 of the 50 questions had no jump at all because their recording was rejected. They are not in the distances.
The one miss starts 1.4 s into the sentence, right at the words that answer the question.

## Result: ask the question first

Keyword search over the twelve recordings plus 10,000 chat messages. Embeddings and the answer model were not used.

| | Before | After |
|---|---|---|
| First result is a good jump | 17/50 | **41/50** |
| A good jump is in the top 10 | 18/50 | **46/50** |
| Segment with the answer is in the top 10 | 37/50 | 45/50 |

GIN + BM25 gives the same good jumps as the app's brute force. pg_textsearch gives 42 instead of 41 for the first result.
The questions still missed in the top 10 are mostly ones where Whisper misheard the words (`chìa khóa` became `trìa khoa`).

## What was wrong, and the fix

| Problem | Example from the test | Fix |
|---|---|---|
| Whisper invents text past the end | One 30 s voice message was **rejected completely**, so it could never be searched | Times come from words, and text faster than 15 words a second is dropped |
| Long pause | Spoken at 41.8 s, stored as 30.0 s | Times come from words |
| Silent start | Spoken at 12.0 s, stored as 0 s | Times come from words |
| Non-stop speech | One segment for 0-28 s, so every answer jumped to 0:00 | Segments over 8 s are cut at a sentence end, else a comma, else the longest pause |

Long segments are common in real speech too: in Tài's 20 clean clips, half of Whisper small's transcribed time is in
segments over 8 s, and the median PhoWhisper segment is 26.6 s.

Cost: transcription of a 79 s recording went from 14.8 s to 15.7 s on an Apple M4 (about 6%).

Also checked in the running app, with a stand-in for OpenRouter: upload, processing, question, citation. Opening one
citation in Chromium started at 65.34 s for a sentence spoken at 65.52 s.

## Limits

- One clear synthetic voice. Real speakers, overlapping speech and phone audio still need a test with times checked by ear.
- The recordings, the questions and the fix were written by the same author.
- Only Whisper small, the app's model, was tested. Transcripts already made for the audio benchmark are unchanged.
- Recordings already in a database keep their old times until they are processed again (see the README).

## Setup

faster-whisper 1.2.1, Whisper small int8 on CPU, language `auto`, as in the app. macOS voice Linh. Postgres 17,
pg_textsearch, BM25 k1 1.2, b 0.75. "Before" is commit 5a38642. The audio is not in the repository. The script rebuilds it
on a Mac, and all transcripts and true times are in `timestamp_result.json`.

```sh
python agenda-bench/timestamp_bench.py /tmp/timestamps > agenda-bench/timestamp_result.json
```
