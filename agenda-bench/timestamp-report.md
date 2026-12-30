# Do citations of recordings jump to the right second?

Covers request 3.3: there was no test showing that our timestamps work. Synthetic speech, so the numbers compare
versions. They are not final accuracy on real recordings.

## Why the existing score could not show it

The shared scorer accepts any 30 s window that overlaps the answer by 1 s, on clips of 45-80 s. On the 36 draft questions
(`eval/questions/questions_v1_draft.jsonl`), a **random** window of the right clip passes 62% of the time, and always
answering with the first 30 s passes 72%. A good score there says little about timestamps.

## The new test

Invented recordings, read by a synthetic voice one sentence at a time, so the start of every sentence is known exactly.
They cover a silent start, long pauses, non-stop speech, background noise and fast speech. The app's own code
transcribes them.

A jump is **good** when playback starts at most 5 s before the sentence and at most 1 s after its start. This rule was
set before scoring.

- **50 questions** over 12 recordings. Six were used to choose the split lengths. Six were written after that code was
  fixed. The Zipformer code was later corrected after looking at all 12.
- **All 170 sentences** of 18 recordings. Six of these have random silences, noise and speed. They were added after the
  Zipformer correction, and the one change after scoring them did not change any count.

## Result

| Version | Questions (50) | All sentences (170) | Random recordings (48) | Median distance |
|---|---|---|---|---|
| Always start at 0:00 | 3 | | | |
| Before: Whisper small | 19 | 71 | 20 | 6.5 s |
| Whisper small + fix | 49 | 168 | 48 | 0.3 s |
| **Zipformer + fix (app now)** | **49** | **167** | **47** | **0.1 s** |

The first version rejected two of the 18 recordings completely. Those have no jump and are not in its distance. The three
Zipformer sentences that miss start 1.1 to 2.2 s late.

## Result: ask the question first

Keyword search over the 12 recordings plus 10,000 chat messages. Embeddings and the answer model were not used.

| | Before | Whisper + fix | Zipformer + fix |
|---|---|---|---|
| First result is a good jump | 17/50 | 41/50 | **43/50** |
| A good jump is in the top 10 | 18/50 | 46/50 | 46/50 |
| Segment with the answer is in the top 10 | 37/50 | 45/50 | **47/50** |

For Zipformer, GIN + BM25 and pg_textsearch give the same counts as the app's brute force.

## Why Zipformer

In the team's audio benchmark it has the lowest word error rate of the five models (0.12 on clean audio). It is also
faster: 45 minutes of audio took 35 s in the app's Docker image, model download included, with 0.9 GB of memory. The
app's Whisper needed about 15 s for 79 s of audio. Its capital letters hurt dense search, so the app stores lowercase.

## What was wrong, and the fix

| Problem | Example from the test | Fix |
|---|---|---|
| Whisper invents text past the end | One 30 s voice message was **rejected completely**, so it could never be searched | Times come from words, and text faster than 15 words a second is dropped |
| Long pause | Spoken at 41.8 s, stored as 30.0 s | Times come from words |
| Silent start | Spoken at 12.0 s, stored as 0 s | Times come from words |
| Zipformer puts the first word at 0 s | `mình` spoken at 12.0 s, stored as 0 s | Words never start before the sound does |
| Non-stop speech | One segment for 0-28 s, so every answer jumped to 0:00 | Segments over 8 s are cut at a sentence end, else a comma, else the longest pause |

Long segments are common in real speech too: in Tài's 20 clean clips, half of Whisper small's transcribed time is in
segments over 8 s, and the median PhoWhisper segment is 26.6 s.

Also checked in the running app with its Docker processor and a stand-in for OpenRouter: upload of audio and video,
processing, question, citation. Opening a citation in Chromium started at the cited second (checked with the Whisper
version, the link has not changed). WAV, OGG, M4A, MP3, WebM and MP4 copies of one recording give matching times.

## Limits

- One clear synthetic voice. Real speakers, overlapping speech and phone audio still need a test with times checked by ear.
- The recordings, the questions and the fix were written by the same author.
- Zipformer only knows Vietnamese. An English test sentence became nonsense.
- The model's license (CC BY-NC-ND 4.0) does not allow commercial use.
- Transcripts already made for the audio benchmark are unchanged.
- Recordings already in a database keep their old times until they are processed again (see the README).

## Setup

sherpa-onnx 2.0.3 with Zipformer-30M int8, and faster-whisper 1.2.1 with Whisper small int8, both on CPU with 2 threads. macOS voice Linh. Postgres 17,
pg_textsearch, BM25 k1 1.2, b 0.75. "Before" is commit 5a38642. The audio is not in the repository. The script rebuilds it
on a Mac, and all transcripts and true times are in `timestamp_result.json`.

```sh
python agenda-bench/timestamp_bench.py /tmp/timestamps > agenda-bench/timestamp_result.json
```
