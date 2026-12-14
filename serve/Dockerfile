FROM python:3.13-slim AS builder
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" PIP_NO_CACHE_DIR=1
COPY serve/requirements.txt .
RUN pip install -r requirements.txt

FROM python:3.13-slim
RUN useradd --create-home --uid 10001 appuser
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 MODEL_PATH=/app/models/model.joblib
WORKDIR /app
COPY serve/ ./serve/
COPY models/model.joblib ./models/model.joblib
USER appuser
EXPOSE 8000
CMD ["uvicorn", "serve.app:app", "--host", "0.0.0.0", "--port", "8000"]
