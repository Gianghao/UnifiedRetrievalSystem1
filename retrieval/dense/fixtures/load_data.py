"""Step 3: a small synthetic corpus"""

import json
import sys
from pathlib import Path

REQUIRED_FIELDS = {
    "chunk_id",
    "conversation_id",
    "source_type",
    "source_id",
    "location",
    "text",
}

ALLOWED_TYPES = {"message", "pdf", "audio", "video"}

# Names follow Tai's extraction tools (tools/pdf-extraction, tools/audio-transcription),
# which produce the chunks: "page", and "start_seconds"/"end_seconds".
LOCATION_KEYS = {
    "message": {"message_id"},
    "pdf": {"page"},
    "audio": {"start_seconds", "end_seconds"},
    "video": {"start_seconds", "end_seconds"},
}


def validate_chunk(chunk, line_number):
    # Check required fields
    missing = REQUIRED_FIELDS - chunk.keys()

    if missing:
        raise ValueError(f"Line {line_number}: Missing fields: {missing}")

    # Check source type
    source_type = chunk["source_type"]

    if source_type not in ALLOWED_TYPES:
        raise ValueError(f"Line {line_number}: Invalid source_type: {source_type}")

    # Check location keys
    expected = LOCATION_KEYS[source_type]
    actual = set(chunk["location"].keys())

    if actual != expected:
        raise ValueError(
            f"Line {line_number}: Invalid location keys "
            f"for {source_type}. Expected {expected}, got {actual}"
        )


def load_chunks(path):
    chunks = []
    seen_ids = set()

    with open(path, encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):

            if not line.strip():
                continue

            chunk = json.loads(line)

            validate_chunk(chunk, line_number)

            chunk_id = chunk["chunk_id"]

            if chunk_id in seen_ids:
                raise ValueError(f"Line {line_number}: Duplicate chunk_id: {chunk_id}")

            seen_ids.add(chunk_id)
            chunks.append(chunk)

    return chunks


def load_queries(path):
    queries = []

    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                queries.append(json.loads(line))

    return queries


def load_qrels(path):
    qrels = {}

    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            # strip() not rstrip("\n"): Windows files end lines with "\r\n"
            query_id, chunk_id = line.strip().split("\t")

            qrels.setdefault(query_id, set()).add(chunk_id)

    return qrels


DENSE = Path(__file__).resolve().parents[1]  # retrieval/dense, so paths work from any folder


def dataset_paths(name="toy"):
    """"toy" -> fixtures/toy_*; anything else -> data/<name>/ (written by chat_to_fixtures.py)."""
    if name == "toy":
        d = DENSE / "fixtures"
        return d / "toy_chunks.jsonl", d / "toy_queries.jsonl", d / "toy_qrels.tsv"
    d = DENSE / "data" / name
    return d / "chunks.jsonl", d / "queries.jsonl", d / "qrels.tsv"


def load_dataset(name="toy"):
    chunks_path, queries_path, qrels_path = dataset_paths(name)
    chunks = load_chunks(chunks_path)
    queries = load_queries(queries_path)
    qrels = load_qrels(qrels_path)

    validate_qrels(qrels, chunks, queries)

    return chunks, queries, qrels


def validate_qrels(qrels, chunks, queries):
    # A qrel pointing at a missing chunk can never be retrieved, so recall would be silently wrong.
    chunk_ids = {c["chunk_id"] for c in chunks}
    query_ids = {q["query_id"] for q in queries}

    for query_id, relevant in qrels.items():
        if query_id not in query_ids:
            raise ValueError(f"qrels: unknown query_id: {query_id}")

        missing = relevant - chunk_ids
        if missing:
            raise ValueError(
                f"qrels: {query_id} points to missing chunk_ids: {missing}"
            )


if __name__ == "__main__":
    chunks, queries, qrels = load_dataset(*sys.argv[1:])  # python fixtures/load_data.py [toy|chat_10000]

    print(f"Loaded {len(chunks)} chunks")
    print(f"Loaded {len(queries)} queries")
    print(f"Loaded {len(qrels)} query relevance groups")
