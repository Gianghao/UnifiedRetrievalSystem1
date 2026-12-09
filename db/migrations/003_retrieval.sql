CREATE EXTENSION IF NOT EXISTS vector;

ALTER TABLE messages ADD COLUMN IF NOT EXISTS embedding vector(1536);
CREATE INDEX IF NOT EXISTS messages_embedding_cosine
  ON messages USING hnsw (embedding vector_cosine_ops)
  WHERE embedding IS NOT NULL;
CREATE INDEX IF NOT EXISTS messages_search_vector
  ON messages USING gin (to_tsvector('simple', body));

CREATE TABLE IF NOT EXISTS retrieval_chunks (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id uuid NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  source_message_id uuid NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
  locator_key text NOT NULL,
  source_type text NOT NULL CHECK (source_type IN ('pdf','audio','video')),
  source_file text NOT NULL,
  page integer,
  start_seconds double precision,
  end_seconds double precision,
  segment_id text,
  content text NOT NULL CHECK (length(content) BETWEEN 1 AND 20000),
  embedding vector(1536) NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (source_message_id, locator_key),
  CHECK (page IS NULL OR page > 0),
  CHECK (start_seconds IS NULL OR start_seconds >= 0),
  CHECK (end_seconds IS NULL OR end_seconds >= 0)
);

CREATE INDEX IF NOT EXISTS retrieval_chunks_conversation
  ON retrieval_chunks (conversation_id);
CREATE INDEX IF NOT EXISTS retrieval_chunks_search_vector
  ON retrieval_chunks USING gin (to_tsvector('simple', content));
CREATE INDEX IF NOT EXISTS retrieval_chunks_embedding_cosine
  ON retrieval_chunks USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS attachment_processing_jobs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  conversation_id uuid NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
  source_message_id uuid NOT NULL UNIQUE REFERENCES messages(id) ON DELETE CASCADE,
  status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','processing','completed','failed')),
  attempts integer NOT NULL DEFAULT 0,
  available_at timestamptz NOT NULL DEFAULT now(),
  claimed_at timestamptz,
  finished_at timestamptz,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS attachment_processing_jobs_ready
  ON attachment_processing_jobs (available_at, created_at)
  WHERE status='pending';

INSERT INTO attachment_processing_jobs(conversation_id,source_message_id)
SELECT m.conversation_id,m.id
FROM messages m JOIN attachments a ON a.message_id=m.id
WHERE (a.mime_type='application/pdf' OR a.mime_type LIKE 'audio/%' OR a.mime_type LIKE 'video/%')
  AND a.content IS NOT NULL AND a.expires_at>now()
ON CONFLICT(source_message_id) DO NOTHING;
