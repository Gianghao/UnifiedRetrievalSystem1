# Commonplace

Commonplace is a local-first messaging prototype with a conversation assistant that answers questions using messages and attached documents or media. PDFs and audio/video attachments are extracted and indexed in the background; standalone research tools can also export source-linked JSON for analysis.

This is a development prototype. Do not use it for sensitive conversations. The local OTP code appears in API logs, there is no end-to-end encryption, and attachment expiration is not a verified secure-erasure or backup-retention policy.

## Current status

- Phone-based registration and sign-in with a development-only OTP flow.
- Mutual contacts and one-to-one conversations.
- Persisted text messages, read receipts, pagination, and WebSocket refresh notifications.
- JPEG, PNG, GIF, WebP, PDF, MP3, WAV, AAC, FLAC, Ogg, WebM, M4A, MP4, MOV, MKV, AVI, MPEG, and 3GP attachments up to 20 MiB each. The API checks file signatures and requires conversation membership to upload or retrieve files.
- A conversation details panel opened from the other person's name. Its **Media**, **Files**, and **Links** tabs browse shared items with pagination.
- Attachment bytes expire 30 days after sending. While the API is running, hourly cleanup clears expired bytes; the filename and message remain. Database storage space is not reclaimed automatically.

Known gaps include production SMS, full session management and account recovery, blocking/reporting, message edits/deletion/replies, malware scanning, external object storage, data backup policy, OCR for scanned pages, and complete browser end-to-end tests. Background extraction and cited answers are a development demo; they need evaluation and production review before use with sensitive data. Read [the project vision](docs/project-vision.md) and [the implementation plan](docs/plan.md) before extending retrieval or media processing.

## Run locally on Windows

### Requirements

- Visual Studio Code and Git for Windows
- Docker Desktop with its WSL 2 engine running and the Docker Compose plugin
- Ports `3000`, `3001`, `55433`, and `6379` free on localhost

Open `D:\ChatGPT\Hao\unified-messaging` in VS Code, start Docker Desktop, then use **Terminal → New Terminal**:

```powershell
docker compose up -d --build
```

Open [http://localhost:3000](http://localhost:3000). To view a development sign-in code, open another terminal and run:

```powershell
docker compose logs -f api
```

Use disposable accounts and valid international phone numbers. Registration and sign-in are separate: register, request a new code, then sign in. Both users must add each other's numbers to create a conversation. From the chat, select the other person's name to browse shared media, files, and links.

Stop the app with:

```powershell
docker compose down
```

This preserves the data directories configured in `docker-compose.yml`. Do not remove them if you need the local database or Redis data. Docker Desktop stores its virtual disk at `D:\DockerData\DockerDesktopWSL` on the original development machine; contributors can set a different Docker disk location in Docker Desktop settings.

### Upgrade an existing database

Compose runs SQL files in `db/migrations` automatically only when PostgreSQL initializes an empty data directory. Apply each migration that your existing database has not received. For a database already on attachments, apply retrieval support with:

```powershell
docker compose up -d db
Get-Content -Raw db/migrations/003_retrieval.sql | docker compose exec -T db psql -v ON_ERROR_STOP=1 -U app -d messaging
docker compose cp db/migrations/005_keyword_search.sql db:/tmp/005.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U app -d messaging -f /tmp/005.sql
docker compose up -d --build
```

The API needs `005_keyword_search.sql` to answer questions. The file is copied instead of piped because PowerShell can corrupt its Vietnamese letters. It fills the search text of existing messages, which locks the tables briefly.

### Run services from VS Code for development

Keep PostgreSQL and Redis running through Compose, then install workspace dependencies:

```powershell
docker compose up -d db redis
npm ci
$env:DATABASE_URL = 'postgres://app:local_password@localhost:55433/messaging'
$env:REDIS_URL = 'redis://localhost:6379'
$env:OTP_SECRET = 'local-development-secret-change-before-sharing'
$env:WEB_ORIGIN = 'http://localhost:3000'
```

For an existing database, apply any migration that has not already been applied. Start the API in one terminal and the web app in another:

```powershell
npm run dev:api
npm run dev:web
```

The API compiles once on startup. Restart it after API changes.

## Checks

From the repository root:

```powershell
npm run build
npm test
npm audit --omit=dev
```

The PostgreSQL concurrency and keyword search tests use `TEST_DATABASE_URL` if set. The attachment integration test also requires `TEST_REDIS_URL` and a built API. The database needs pgvector, as in the Compose image. The tests create and remove isolated schemas; use a disposable local test database. Never point them at a database with valuable data.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branch, change, security, and review expectations. The [development guide](docs/development-guide.md) describes the product goal, current and planned architecture, collaboration rules, and design artifacts. Never commit `.env` files, credentials, Docker data, user attachments, model files, or local databases. Before staging, inspect `git status` and stage only files inside this repository.

## Four-week retrieval research

The five member-specific research briefs and their shared experimental rules are in [docs/team-research](docs/team-research/README.md). They are based on the current research proposal and are intended to guide the first presentation and prototype evaluation.

The [PDF page extraction experiment](tools/pdf-extraction/README.md) is a standalone local processing tool for Tài's workstream. The application uses it in its background processor to index page-numbered text and source metadata; it reports pages with no extractable text, which may need OCR.

The app transcribes with [`transcribe_vietnamese.py`](tools/audio-transcription/transcribe_vietnamese.py). The separate [audio and video transcription experiment](tools/audio-transcription/README.md) produces timestamped ASR segments using a pinned multilingual Whisper small model on CPU. Pass `--video` to transcribe a video's first audio track and get JSON with timestamps relative to the original video. Both input types support fixed language codes, automatic language detection, and mixed-language decoding. The JSON records source IDs, language mode, processing settings, and review status.

### Ask questions about a conversation

The conversation view has a right-side assistant. It embeds text with OpenRouter, combines BM25 keyword and vector rankings with reciprocal-rank fusion, then sends the top 10 text candidates as JSON to the configured chat model. This JSON is an internal API payload generated from retrieved text; the user does not select or upload a JSON file. The earlier file control was for manually importing standalone extraction output and has been removed now that attachment extraction runs in the background. The model returns one answer and one candidate ID; the API validates that citation and maps it back to the message, PDF page, or audio/video timecode. Ask “Summarize the last 15 days” to summarize persisted text messages from that window with a message citation. Attachment bytes are never sent to OpenRouter.

Add this entry to the root `.env` file, without quotes:

```dotenv
OPEN_ROUTER_KEY=your-openrouter-key
```

Compose reads that setting and passes it to the API and background processor. Keep the file local and never commit it. Recreate the services so they receive the setting and build the worker:

```powershell
docker compose up -d --build api processor web
```

The answer model defaults to `openai/gpt-4.1-mini` and can be changed with `OPENROUTER_MODEL` in `.env`. Embeddings use `openai/text-embedding-3-small`. For an existing database, apply `db/migrations/003_retrieval.sql` and `db/migrations/005_keyword_search.sql` once before asking a question. Fresh databases receive it during initialization.

### Keyword search

Keyword search finds messages and attachment text that share any word with the question and ranks them with BM25 inside that conversation.

- **Numbers:** spelled-out numbers also match digits, in both directions (`hai mươi` and `20`). Not covered: `20tr`, `2 triệu rưỡi`, and `năm` alone, which also means "year".
- **No accents:** a question typed without accents (`mat khau wifi`) matches accented text. Known gap: an accented question can miss a message that was typed without accents.

Measurements are in [the keyword search report](agenda-bench/keyword-search-report.md).

### Recording timestamps

An audio or video citation opens at the start of the segment that supports the answer. Segment times come from word times, and speech longer than 8 seconds is cut into shorter segments, so playback starts close to the answer. Measurements are in [the timestamp report](agenda-bench/timestamp-report.md).

The processor transcribes with [Zipformer-30M-RNNT-6000h](https://huggingface.co/hynt/Zipformer-30M-RNNT-6000h) by hynt, in the [sherpa-onnx int8 version](https://huggingface.co/csukuangfj2/sherpa-onnx-zipformer-vi-30M-int8-2026-02-09). It only knows Vietnamese: speech in other languages becomes nonsense text. Its license is CC BY-NC-ND 4.0, so the app cannot be used commercially with this model.

Recordings processed before this change keep their old text and times. To process them again, rebuild the processor and run this once. It sends their text to OpenRouter for new embeddings, and they cannot be searched until the processor finishes:

```powershell
docker compose up -d --build processor
docker compose cp tools/processing-worker/reprocess_recordings.sql db:/tmp/reprocess.sql
docker compose exec -T db psql -v ON_ERROR_STOP=1 -U app -d messaging -f /tmp/reprocess.sql
```

### How answer generation runs

1. Upload a PDF, audio file, or video to a conversation as usual. No JSON import is needed.
2. The API queues the attachment in PostgreSQL. The background `processor` extracts PDF page text or transcribes audio/video, embeds the extracted text, and stores source locations. Audio transcription uses a local Vietnamese Zipformer model on CPU; its first run downloads the model (about 33 MB) into `D:\DockerData\models`.
3. Type a question in the conversation's right-side assistant. It embeds unindexed message text, fuses keyword and vector candidates with RRF, and sends the question and top retrieved text excerpts as JSON to OpenRouter.
4. The assistant returns an answer with one validated source. Click a message citation to jump to it, a PDF citation to open its page, or an audio/video citation to open at its timecode.

The uploaded attachment bytes stay in PostgreSQL and are processed locally. Only the question and retrieved text excerpts are sent to OpenRouter for embeddings and answer generation. If an attachment is still processing, the assistant says to retry shortly. If you run the API directly instead of Compose, set `OPEN_ROUTER_KEY` in that PowerShell session before `npm run dev:api`; direct API startup does not load the root `.env` automatically.

### Optional OpenRouter answer generation for retrieval runs

`agenda-bench/strategies_bench.py` can optionally pass the top 10 hybrid RRF + BGE-reranked chunks to OpenRouter and include the grounded answer in each per-query result. The existing benchmark metrics and retrieval stages do not require OpenRouter. Set `OPENROUTER_GENERATE=1` and `OPEN_ROUTER_KEY` in the process environment; optionally set `OPENROUTER_MODEL` (default `openai/gpt-4o-mini`). The key is never read from a file or emitted in results. Answers are benchmark output over the selected synthetic or chat dataset, separate from the in-app assistant.
