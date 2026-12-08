"""Extract and index supported conversation attachments in the background."""
import json
import os
from pathlib import Path
import tempfile
import time
import urllib.error
import urllib.request
import sys

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "pdf-extraction"))
sys.path.insert(0, str(ROOT / "tools" / "audio-transcription"))
from extract_pdf import extract_pages
from transcribe_audio import transcribe_audio

EMBEDDING_MODEL = "openai/text-embedding-3-small"
MAX_CHUNK_CHARS = 5000
MAX_ATTEMPTS = 5


def openrouter_embeddings(texts):
    key = os.environ.get("OPEN_ROUTER_KEY")
    if not key:
        raise RuntimeError("OPEN_ROUTER_KEY is not configured for the processing worker")
    vectors = []
    for offset in range(0, len(texts), 64):
        batch = texts[offset : offset + 64]
        request = urllib.request.Request(
            "https://openrouter.ai/api/v1/embeddings",
            data=json.dumps({"model": EMBEDDING_MODEL, "dimensions": 1536, "input": batch}).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = json.loads(response.read())
        except (urllib.error.URLError, urllib.error.HTTPError) as error:
            raise RuntimeError("OpenRouter embedding request failed") from error
        rows = body.get("data")
        if not isinstance(rows, list) or len(rows) != len(batch):
            raise RuntimeError("OpenRouter returned incomplete embeddings")
        rows.sort(key=lambda row: row["index"])
        for row in rows:
            embedding = row.get("embedding")
            if not isinstance(embedding, list) or len(embedding) != 1536:
                raise RuntimeError("OpenRouter returned an invalid embedding")
            vectors.append("[" + ",".join(map(str, embedding)) + "]")
    return vectors


def split_text(text):
    text = text.strip()
    if len(text) <= MAX_CHUNK_CHARS:
        return [text] if text else []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + MAX_CHUNK_CHARS, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + MAX_CHUNK_CHARS // 2, end)
            if boundary > start:
                end = boundary
        piece = text[start:end].strip()
        if piece:
            chunks.append((piece, start, end))
        if end >= len(text):
            break
        start = max(end - 300, start + 1)
    return chunks


def text_records(document, source_type, source_id, source_file, conversation_id):
    records = []
    if source_type == "pdf":
        for page in document:
            if page.get("status") != "ok":
                continue
            for index, item in enumerate(split_text(page.get("text", ""))):
                text, _, _ = item if isinstance(item, tuple) else (item, 0, len(item))
                records.append({
                    "locator": f"page:{page['page']}:part:{index + 1}",
                    "source_type": "pdf", "source_file": source_file,
                    "page": page["page"], "start_seconds": None,
                    "end_seconds": None, "segment_id": None, "text": text,
                })
        return records

    for segment in document.get("segments", []):
        original = segment.get("text", "").strip()
        pieces = split_text(original)
        for index, item in enumerate(pieces):
            text, start_char, end_char = item if isinstance(item, tuple) else (item, 0, len(item))
            duration = max(0.0, float(segment.get("end_seconds", 0)) - float(segment.get("start_seconds", 0)))
            scale = duration / max(1, len(original))
            start_time = float(segment.get("start_seconds", 0)) + start_char * scale
            end_time = float(segment.get("start_seconds", 0)) + end_char * scale
            segment_id = segment.get("segment_id") or f"{source_id}:segment:{len(records) + 1:04d}"
            records.append({
                "locator": f"segment:{segment_id}:part:{index + 1}",
                "source_type": source_type, "source_file": source_file,
                "page": None, "start_seconds": round(start_time, 3),
                "end_seconds": round(end_time, 3), "segment_id": segment_id,
                "text": text,
            })
    return records


def claim_job(conn):
    with conn.transaction():
        row = conn.execute(
            "SELECT j.id,j.conversation_id,j.source_message_id,j.attempts,a.filename,a.mime_type,a.content "
            "FROM attachment_processing_jobs j JOIN attachments a ON a.message_id=j.source_message_id "
            "JOIN messages m ON m.id=j.source_message_id "
            "WHERE ((j.status='pending' AND j.available_at<=now()) "
            "OR (j.status='processing' AND j.claimed_at<now()-interval '30 minutes')) "
            "AND a.content IS NOT NULL "
            "AND a.expires_at>now() AND m.deleted_at IS NULL "
            "ORDER BY j.created_at LIMIT 1 FOR UPDATE OF j SKIP LOCKED"
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE attachment_processing_jobs SET status='processing',attempts=attempts+1,claimed_at=now(),last_error=NULL WHERE id=%s",
            (row["id"],),
        )
        row["attempts"] += 1
        return row


def process_job(conn, job):
    mime = job["mime_type"]
    source_type = "pdf" if mime == "application/pdf" else "video" if mime.startswith("video/") else "audio"
    suffix = Path(job["filename"]).suffix or {"pdf": ".pdf", "audio": ".audio", "video": ".video"}[source_type]
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as source:
        source.write(bytes(job["content"]))
        path = Path(source.name)
    try:
        source_id = str(job["source_message_id"])
        conversation_id = str(job["conversation_id"])
        if source_type == "pdf":
            document = extract_pages(path, source_id, conversation_id)
        else:
            document = transcribe_audio(
                path,
                source_id=source_id,
                conversation_id=conversation_id,
                language="auto",
                cache_dir=Path(os.environ.get("PROCESSING_MODEL_CACHE", "/models/processing")),
                video=source_type == "video",
            )
    finally:
        path.unlink(missing_ok=True)

    records = text_records(document, source_type, source_id, job["filename"], conversation_id)
    if not records:
        raise RuntimeError("No searchable text was extracted from this attachment")
    vectors = openrouter_embeddings([record["text"] for record in records])
    with conn.transaction():
        for record, vector in zip(records, vectors):
            conn.execute(
                "INSERT INTO retrieval_chunks(conversation_id,source_message_id,locator_key,source_type,source_file,page,start_seconds,end_seconds,segment_id,content,embedding) "
                "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::vector) "
                "ON CONFLICT(source_message_id,locator_key) DO UPDATE SET source_type=EXCLUDED.source_type,source_file=EXCLUDED.source_file,page=EXCLUDED.page,start_seconds=EXCLUDED.start_seconds,end_seconds=EXCLUDED.end_seconds,segment_id=EXCLUDED.segment_id,content=EXCLUDED.content,embedding=EXCLUDED.embedding",
                (job["conversation_id"],job["source_message_id"],record["locator"],record["source_type"],record["source_file"],record["page"],record["start_seconds"],record["end_seconds"],record["segment_id"],record["text"],vector),
            )
        conn.execute("UPDATE attachment_processing_jobs SET status='completed',finished_at=now(),last_error=NULL WHERE id=%s",(job["id"],))
    print(json.dumps({"event":"attachment_indexed","source_id":source_id,"chunks":len(records)}))


def fail_job(conn, job, error):
    failed = job["attempts"] >= MAX_ATTEMPTS
    delay = min(60 * (2 ** (job["attempts"] - 1)), 3600)
    conn.execute(
        "UPDATE attachment_processing_jobs SET status=%s,available_at=now()+(%s * interval '1 second'),claimed_at=NULL,finished_at=CASE WHEN %s THEN now() ELSE NULL END,last_error=%s WHERE id=%s",
        ("failed" if failed else "pending",delay,failed,str(error)[:1000],job["id"]),
    )
    print(json.dumps({"event":"attachment_processing_failed","source_id":str(job["source_message_id"]),"attempt":job["attempts"],"will_retry":not failed,"error":str(error)[:300]}))


def main():
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is required")
    if not os.environ.get("OPEN_ROUTER_KEY"):
        print(json.dumps({"event":"processor_waiting_for_config","required":"OPEN_ROUTER_KEY"}), flush=True)
        while True:
            time.sleep(30)
    Path(os.environ.get("PROCESSING_MODEL_CACHE", "/models/processing")).mkdir(parents=True, exist_ok=True)
    with psycopg.connect(database_url, row_factory=dict_row, autocommit=True) as conn:
        while True:
            job = claim_job(conn)
            if not job:
                time.sleep(3)
                continue
            try:
                process_job(conn, job)
            except Exception as error:
                fail_job(conn, job, error)


if __name__ == "__main__":
    main()
