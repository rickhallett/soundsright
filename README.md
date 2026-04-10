# SoundsRight

Voice-fidelity pipeline: client-specific AI alignment via structured rubrics and preference scoring.

Ingest a client's text corpus. Analyse their style. Derive scoring dimensions. Generate content in their voice. Score it (LLM-as-judge + human). Close the feedback loop.

## Quick Start

```bash
# Start backing services
docker compose -f infra/docker-compose.yml up -d

# Run migrations
make migrate

# Create a client
voicectl client add "Aura Enache" --slug aura

# Ingest corpus text
voicectl corpus ingest aura --source ./texts/

# Analyse style
voicectl corpus analyse aura

# Derive rubric
voicectl rubric derive aura

# Generate content
voicectl generate aura --topic "morning qi gong routine"

# Generate scoring link for client
voicectl client token aura

# Start the web server
voicectl serve
```

## Architecture

Modular monolith: one FastAPI process, one Celery worker, PostgreSQL + pgvector, Redis.

Five domains: corpus (ingestion + analysis), rubric (dimension derivation), generator (style-conditioned content), scorer (LLM-as-judge + human), web (Jinja2/HTMX scoring UI).

See the full design specification for details.

## Development

```bash
uv sync           # Install dependencies
make dev          # Start Docker Compose
make test         # Run tests
make migrate      # Run database migrations
make serve        # Start dev server
```
