# --- Stage 1: Builder ---
FROM python:3.13-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

WORKDIR /app
COPY pyproject.toml .

RUN uv venv /opt/venv && \
    . /opt/venv/bin/activate && \
    uv pip install .

# --- Stage 2: Runtime ---
FROM python:3.13-slim

RUN addgroup --system app && adduser --system --group app

WORKDIR /app

# Kreiramo folder za bazu i dodeljujemo prava korisniku 'app'
RUN mkdir -p /app/data && chown -R app:app /app/data

# Kopiramo virtuelno okruženje
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Kopiramo izvorni kod, migracije i konfiguraciju za Alembic (Kao u order-service)
COPY --chown=app:app ./src ./src
COPY --chown=app:app ./src/db/migrations ./alembic
COPY --chown=app:app alembic.ini .

USER app
EXPOSE 8001

# PRVO pokrećemo migracije da se kreira baza, pa onda dižemo Uvicorn na portu 8001
CMD ["sh", "-c", "alembic upgrade head && python -m uvicorn src.main:app --host 0.0.0.0 --port 8001"]