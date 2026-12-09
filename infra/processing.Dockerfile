FROM python:3.12-slim
WORKDIR /app
COPY tools/pdf-extraction tools/pdf-extraction
COPY tools/audio-transcription tools/audio-transcription
COPY tools/processing-worker tools/processing-worker
RUN python -m pip install --no-cache-dir -r tools/processing-worker/requirements.txt
ENV PYTHONUNBUFFERED=1
ENV PROCESSING_MODEL_CACHE=/models/processing
CMD ["python", "tools/processing-worker/worker.py"]
