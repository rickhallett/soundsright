from app.celery_app import celery
from app.config import settings
from app.cost import check_cost_ceiling
from app.db import SessionLocal
from app.models import Artifact, RubricDimension, Score


@celery.task(name="auto_score", queue="score")
def auto_score(artifact_id: str) -> dict:
    """Score an artifact using LLM-as-judge.

    Loads the artifact, gets its rubric dimensions (matching rubric_version),
    checks the cost ceiling, calls judge_artifact, and stores Score records
    with scorer_type='llm_judge' and scorer_id=artifact.model.
    """
    db = SessionLocal()
    try:
        artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
        if not artifact:
            raise ValueError(f"Artifact {artifact_id} not found")

        # Load rubric dimensions for this artifact's rubric_version
        dimensions = (
            db.query(RubricDimension)
            .filter(
                RubricDimension.client_id == artifact.client_id,
                RubricDimension.rubric_version == artifact.rubric_version,
            )
            .all()
        )

        if not dimensions:
            raise ValueError(
                f"No rubric dimensions found for client {artifact.client_id} "
                f"version {artifact.rubric_version}"
            )

        # Build dimension dicts for the judge
        dim_dicts = [
            {
                "id": str(d.id),
                "name": d.name,
                "label": d.label,
                "description": d.description,
            }
            for d in dimensions
        ]

        # Pre-flight cost check (estimate ~0.01 USD per judge call)
        check_cost_ceiling(0.01, settings.cost_ceiling_usd, db)

        from app.scorer.judge import judge_artifact

        scores, cost_usd = judge_artifact(artifact.generated_text, dim_dicts)

        # Store Score records
        for s in scores:
            score = Score(
                artifact_id=artifact_id,
                dimension_id=s["dimension_id"],
                score=s["score"],
                scorer_type="llm_judge",
                scorer_id=artifact.model,
            )
            db.add(score)

        db.commit()

        return {"scores": len(scores), "cost_usd": float(cost_usd)}
    finally:
        db.close()
