FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN useradd --create-home --uid 1000 app
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY config ./config
COPY data ./data
RUN pip install .

RUN mkdir -p /app/.audit /app/.local_state && chown -R app:app /app
USER app

EXPOSE 8080
CMD ["uvicorn", "invoice_dispute_resolution.api.app:app", "--host", "0.0.0.0", "--port", "8080"]
