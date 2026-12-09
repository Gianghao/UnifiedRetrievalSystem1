FROM python:3.12-slim
WORKDIR /app
COPY tools/embedding-service/requirements.txt requirements.txt
RUN python -m pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt
COPY tools/embedding-service/server.py server.py
ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/models/embedder
EXPOSE 8000
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
