# --- Stage 1: Builder ---
FROM python:3.13-slim AS builder

# Instaliraj build alate potrebne za C ekstenzije
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip install uv

WORKDIR /app

# Kopiraj fajlove za zavisnosti
COPY pyproject.toml .
# Instaliraj zavisnosti u virtuelno okruženje
RUN uv venv /opt/venv && \
    . /opt/venv/bin/activate && \
    uv pip install .

# --- Stage 2: Runtime ---
FROM python:3.13-slim

# Kreiraj korisnika
RUN addgroup --system app && adduser --system --group app

WORKDIR /app

# Kreiraj folder za bazu i dodeli prava korisniku 'app'
# Ovo nam omogućava da baza živi unutar kontejnera bez problema sa dozvolama
RUN mkdir -p /app/data && chown -R app:app /app/data

# Kopiraj virtuelno okruženje i podesi PATH
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Kopiraj izvorni kod, migracije i konfiguraciju
COPY --chown=app:app ./src ./src
COPY --chown=app:app ./src/db/migrations ./alembic
COPY --chown=app:app alembic.ini .

# Prebaci se na korisnika app
USER app

EXPOSE 8000

# Pokretanje migracija i aplikacije
CMD ["sh", "-c", "alembic upgrade head && python -m uvicorn src.main:app --host 0.0.0.0 --port 8000"]