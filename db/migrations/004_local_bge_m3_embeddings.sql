-- Switch embeddings from OpenAI text-embedding-3-small (1536) to local BAAI/bge-m3 (1024).
-- Vectors from different models are not comparable, so old vectors are discarded:
-- message embeddings are recomputed lazily on the next question, and attachment
-- chunks are rebuilt by re-queueing every processing job.
DROP INDEX IF EXISTS messages_embedding_cosine;
DROP INDEX IF EXISTS retrieval_chunks_embedding_cosine;

UPDATE messages SET embedding = NULL WHERE embedding IS NOT NULL;
ALTER TABLE messages ALTER COLUMN embedding TYPE vector(1024);

DELETE FROM retrieval_chunks;
ALTER TABLE retrieval_chunks ALTER COLUMN embedding TYPE vector(1024);

CREATE INDEX IF NOT EXISTS messages_embedding_cosine
  ON messages USING hnsw (embedding vector_cosine_ops)
  WHERE embedding IS NOT NULL;
CREATE INDEX IF NOT EXISTS retrieval_chunks_embedding_cosine
  ON retrieval_chunks USING hnsw (embedding vector_cosine_ops);

UPDATE attachment_processing_jobs
SET status='pending', attempts=0, available_at=now(), claimed_at=NULL, finished_at=NULL, last_error=NULL;
