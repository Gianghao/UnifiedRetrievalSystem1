-- Transcribe recordings again after a change to the transcriber. They cannot be searched until the processor finishes.
BEGIN;
CREATE TEMP TABLE again ON COMMIT DROP AS SELECT message_id FROM attachments
  WHERE mime_type ~ '^(audio|video)/' AND content IS NOT NULL AND expires_at > now();
DELETE FROM retrieval_chunks WHERE source_message_id IN (SELECT message_id FROM again);
UPDATE attachment_processing_jobs SET status='pending', attempts=0, available_at=now(), claimed_at=NULL, finished_at=NULL, last_error=NULL
  WHERE source_message_id IN (SELECT message_id FROM again);
COMMIT;
