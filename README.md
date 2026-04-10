<p align="center">
  <h1 align="center">SoundsRight</h1>
  <p align="center">
    Voice-fidelity pipeline for client-specific AI alignment
    <br />
    <em>Ingest. Analyse. Derive. Generate. Score. Close the loop.</em>
  </p>
</p>

<p align="center">
  <a href="https://github.com/rickhallett/soundsright/blob/main/LICENSE"><img src="https://img.shields.io/github/license/rickhallett/soundsright" alt="License" /></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Celery-5.4%2B-37814a?logo=celery&logoColor=white" alt="Celery" />
  <img src="https://img.shields.io/badge/pgvector-semantic%20search-336791?logo=postgresql&logoColor=white" alt="pgvector" />
  <img src="https://img.shields.io/badge/HTMX-2.0-3366cc?logo=htmx&logoColor=white" alt="HTMX" />
  <img src="https://img.shields.io/badge/k3s-homelab-326CE5?logo=k3s&logoColor=white" alt="k3s" />
  <img src="https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white" alt="Docker" />
</p>

```mermaid
graph TD
    subgraph pipeline ["SoundsRight Pipeline"]
        INGEST["Corpus Ingest"] --> ANALYSE["Style Analysis<br/><small>LLM forensic linguistics</small>"]
        ANALYSE --> DERIVE["Rubric Derivation<br/><small>4-7 scoring dimensions per client</small>"]
        DERIVE --> GENERATE["Content Generation<br/><small>pgvector few-shot retrieval</small>"]
        GENERATE --> JUDGE["LLM-as-Judge<br/><small>auto-score baseline</small>"]
        GENERATE --> SCORE["Human Scoring<br/><small>Jinja2 + HTMX mobile UI</small>"]
        JUDGE --> PAIRS["Preference Pairs"]
        SCORE --> PAIRS
        PAIRS -->|"high-scored artifacts<br/>become few-shot examples"| GENERATE
    end

    subgraph infra ["Infrastructure"]
        PG[("PostgreSQL + pgvector")]
        REDIS["Redis"]
        CELERY["Celery Worker<br/><small>4 queues</small>"]
    end

    ANALYSE & DERIVE & GENERATE & JUDGE -.->|"async tasks"| CELERY
    pipeline -.-> PG
    CELERY -.-> REDIS
```

---

## What is SoundsRight?

SoundsRight makes AI-generated content sound like a specific human. Not "wellness content." Not "content in your style." Content that a client's audience would recognise in three sentences.

Standard AI writes generic text. Fine-tuning costs a quarter million dollars for a single voice. SoundsRight sits in between: structured rubrics, preference scoring, and retrieval-augmented style transfer deliver 80% of fine-tuning quality at 1% of the cost. No weight updates required.

The pipeline ingests a client's actual words, builds a forensic style analysis, derives scoring dimensions unique to that voice, generates content conditioned on those dimensions, and scores the output -- both via LLM-as-judge and human feedback. High-scored artifacts feed back as few-shot examples. The system improves by showing the model what "right" looks like, repeatedly, with structure.

## Architecture

```
soundsright/
├── app/
│   ├── main.py              # FastAPI -- mounts all domain routers
│   ├── celery_app.py         # Celery -- 4 queues (corpus, rubric, generate, score)
│   ├── db.py                 # SQLAlchemy + pgvector
│   ├── models.py             # 8 ORM models
│   ├── schemas.py            # Pydantic request/response contracts
│   ├── cost.py               # Per-call cost tracking with ceiling enforcement
│   ├── embed.py              # OpenAI text-embedding-3-small
│   │
│   ├── corpus/               # Ingest text, LLM style analysis
│   ├── rubric/               # Derive scoring dimensions from analysis
│   ├── generator/            # pgvector retrieval + style-conditioned generation
│   ├── scorer/               # LLM-as-judge, preference pair derivation
│   └── web/                  # Jinja2 + HTMX client scoring UI
│
├── cli/voicectl/             # Operator CLI (Click)
├── infra/                    # Docker Compose, Dockerfile, K8s manifests
├── migrations/               # PostgreSQL schema (pgvector, 8 tables)
└── tests/                    # 25 tests, 0.3s
```

**Deployment model:** Modular monolith. One FastAPI process serves all API routes and the scoring web UI. One Celery worker processes all four queues. One Dockerfile, one container image. Code is logically separated by domain directory but deployed as a single unit on Ryzen k3s.

## Design Principles

- **Voice fidelity is measurable.** Rubric dimensions are derived from each client's actual communication patterns -- not predefined templates. Scores are per-dimension, aggregated computationally.
- **The feedback loop is the product.** Preference pairs derived from score deltas feed high-scoring artifacts back as few-shot examples. Generation quality improves without weight updates.
- **Cost tracking is first-class.** Every LLM call records its token cost. Cumulative spend is enforced against a configurable ceiling. No silent API calls.
- **Semantic retrieval prevents overfitting.** pgvector cosine similarity retrieves topically relevant examples -- not just highest-scored. A client with 50 posts about breathwork won't contaminate content about diet.
- **Multi-tenant from day one.** Client is the top-level entity. Rubrics are per-client and versioned. A second client requires zero code changes.

## Tech Stack

| Concern | Technology |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI |
| Queue | Redis + Celery (4 dedicated queues) |
| Database | PostgreSQL + pgvector |
| Web UI | Jinja2 + HTMX (server-rendered, mobile-first) |
| CLI | Click (`voicectl`) |
| LLM | Anthropic SDK (analysis, derivation, generation, judging) |
| Embeddings | OpenAI text-embedding-3-small (1536d) |
| Containers | Docker Compose |
| Orchestration | k3s on Ryzen bare metal |
| Deps | uv |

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

## CLI Reference

```bash
voicectl client add <name> --slug <slug>    # Create client
voicectl client list                        # List clients
voicectl client token <slug>                # Generate scoring URL
voicectl client token-revoke <token>        # Revoke a token
voicectl corpus ingest <slug> --source ./   # Bulk ingest from directory
voicectl corpus analyse <slug>              # Enqueue style analysis
voicectl rubric derive <slug>               # Enqueue rubric derivation
voicectl rubric show <slug>                 # Show current dimensions
voicectl generate <slug> --topic "..."      # Generate content
voicectl score auto <slug>                  # LLM-as-judge all unscored
voicectl score export <slug> --format pairs # Export preference pairs (JSONL)
voicectl cost <slug> --by stage             # Cost breakdown
voicectl jobs list                          # Active Celery tasks
voicectl serve                              # Start web server
```

## Development

```bash
uv sync           # Install dependencies
make dev          # Start Docker Compose
make test         # Run tests (25 passed, 0.3s)
make migrate      # Run database migrations
make serve        # Start dev server
```

## License

[MIT](LICENSE)
