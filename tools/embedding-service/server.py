"""Local embedding service for BAAI/bge-m3 (dense, 1024 dimensions, L2-normalized)."""
import os
import threading
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer

MODEL_NAME = os.environ.get("EMBEDDING_MODEL", "BAAI/bge-m3")
MAX_SEQ_LENGTH = int(os.environ.get("EMBEDDING_MAX_SEQ_LENGTH", "2048"))
MAX_BATCH = 64
MAX_TEXT_CHARS = 20000

state = {}
encode_lock = threading.Lock()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # The model is downloaded into HF_HOME on first start, then loaded from cache.
    model = SentenceTransformer(MODEL_NAME, device="cpu")
    model.max_seq_length = MAX_SEQ_LENGTH
    state["model"] = model
    state["dimensions"] = model.get_sentence_embedding_dimension()
    yield


app = FastAPI(lifespan=lifespan)


class EmbedRequest(BaseModel):
    input: List[str] = Field(min_length=1, max_length=MAX_BATCH)


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "dimensions": state["dimensions"]}


@app.post("/embed")
def embed(request: EmbedRequest):
    if any(not text.strip() or len(text) > MAX_TEXT_CHARS for text in request.input):
        raise HTTPException(status_code=400, detail="Each input must be 1-20000 non-blank characters.")
    with encode_lock:
        vectors = state["model"].encode(
            request.input, batch_size=8, normalize_embeddings=True, convert_to_numpy=True
        )
    return {
        "model": MODEL_NAME,
        "dimensions": state["dimensions"],
        "data": [{"index": i, "embedding": vector.tolist()} for i, vector in enumerate(vectors)],
    }
