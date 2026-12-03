"""Step 4 tests for search_numpy.search(). The `model` fixture comes from conftest.py."""

import json

import pytest

from search_numpy import embed_chunks, search

pytestmark = pytest.mark.slow  # every test here needs BGE-M3 on the GPU

# Own tiny corpus, so the tests don't depend on the toy fixtures.
CHUNKS = [
    {"chunk_id": "a1", "conversation_id": "conv_A", "source_type": "pdf",
     "source_id": "a.pdf", "location": {"page": 1}, "text": "The robot uses differential drive."},
    {"chunk_id": "a2", "conversation_id": "conv_A", "source_type": "message",
     "source_id": "chat_A", "location": {"message_id": "m_1"}, "text": "Lunch is at noon."},
    {"chunk_id": "a3", "conversation_id": "conv_A", "source_type": "audio",
     "source_id": "meeting.wav", "location": {"start_seconds": 12.4, "end_seconds": 18.9},
     "text": "Each wheel has its own motor, so it turns by changing wheel speeds."},
    # conv_B holds the PERFECT answer; a conv_A query must still never see it.
    {"chunk_id": "b1", "conversation_id": "conv_B", "source_type": "message",
     "source_id": "chat_B", "location": {"message_id": "m_2"},
     "text": "How does the robot move? It uses differential drive."},
]

ROW_FIELDS = {"run_id", "query_id", "method", "rank", "chunk_id", "score", "candidate_rank",
              "t_candidate", "t_rerank", "t_total", "conversation_id", "source_type",
              "source_id", "location", "text"}


@pytest.fixture(scope="module")
def vecs(model):
    return embed_chunks(model, CHUNKS)


def make_query(convs):
    return {"query_id": "t1", "text": "How does the robot move?",
            "query_type": "paraphrase", "authorized_conversation_ids": convs}


def test_embed_shape(vecs):
    assert vecs.shape == (len(CHUNKS), 1024)


def test_never_returns_unauthorised_chunk(model, vecs):
    rows = search(model, make_query(["conv_A"]), CHUNKS, vecs, k=5)
    assert "b1" not in [r["chunk_id"] for r in rows]
    assert all(r["conversation_id"] == "conv_A" for r in rows)


def test_authorised_perfect_answer_ranks_first(model, vecs):
    rows = search(model, make_query(["conv_A", "conv_B"]), CHUNKS, vecs, k=3)
    assert rows[0]["chunk_id"] == "b1"


def test_ranks_and_scores(model, vecs):
    rows = search(model, make_query(["conv_A", "conv_B"]), CHUNKS, vecs, k=3)
    assert [r["rank"] for r in rows] == [1, 2, 3]
    scores = [r["score"] for r in rows]
    assert scores == sorted(scores, reverse=True)


def test_results_are_traceable(model, vecs):
    rows = search(model, make_query(["conv_A"]), CHUNKS, vecs, k=5)
    for r in rows:
        assert r["source_id"]
        assert isinstance(r["location"], dict) and r["location"]


def test_row_format_matches_team_proposal(model, vecs):
    rows = search(model, make_query(["conv_A"]), CHUNKS, vecs, k=5)
    for r in rows:
        assert set(r) == ROW_FIELDS
        assert r["method"] == "dense" and r["query_id"] == "t1"
        assert r["candidate_rank"] is None and r["t_rerank"] is None
        assert r["t_total"] >= 0
        json.dumps(r, ensure_ascii=False)  # must be writable to jsonl


def test_k_larger_than_allowed(model, vecs):
    rows = search(model, make_query(["conv_A"]), CHUNKS, vecs, k=10)
    assert len(rows) == 3  # conv_A only has 3 chunks, no crash
