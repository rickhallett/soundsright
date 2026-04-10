from sqlalchemy import func

from app.celery_app import celery
from app.config import settings
from app.cost import check_cost_ceiling
from app.db import SessionLocal
from app.embed import embed_text
from app.models import Artifact, Client, RubricDimension


@celery.task(name="generate_content", queue="generate")
def generate_content_task(client_id: str, topic: str) -> dict:
    """Generate content in the client's voice and store as an Artifact.

    Loads client, checks cost ceiling, calls the generation engine,
    embeds the output, stores the Artifact, and enqueues auto-scoring.
    """
    db = SessionLocal()
    try:
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise ValueError(f"Client {client_id} not found")

        # Get current rubric version (default 0 if none)
        rubric_version = (
            db.query(func.max(RubricDimension.rubric_version))
            .filter(RubricDimension.client_id == client_id)
            .scalar()
        ) or 0

        # Pre-flight cost check (estimate ~0.02 USD per generation)
        check_cost_ceiling(0.02, settings.cost_ceiling_usd, db)

        from app.generator.engine import generate_content

        generated_text, cost_usd = generate_content(db, client_id, topic)

        # Embed the generated text for future retrieval
        embedding = embed_text(generated_text)

        artifact = Artifact(
            client_id=client_id,
            prompt=topic,
            generated_text=generated_text,
            embedding=embedding,
            model=settings.generation_model,
            rubric_version=rubric_version,
            status="pending_score",
            cost_usd=cost_usd,
        )
        db.add(artifact)
        db.commit()
        db.refresh(artifact)

        # Auto-enqueue LLM-as-judge scoring
        from app.scorer.tasks import auto_score

        auto_score.delay(str(artifact.id))

        return {"artifact_id": str(artifact.id), "cost_usd": float(cost_usd)}
    finally:
        db.close()
