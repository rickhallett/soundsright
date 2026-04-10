from sqlalchemy import func

from app.celery_app import celery
from app.config import settings
from app.cost import check_cost_ceiling
from app.db import SessionLocal
from app.models import RubricDimension, StyleAnalysis


@celery.task(name="derive_rubric", queue="rubric")
def derive_rubric(client_id: str) -> dict:
    """Derive rubric dimensions from the latest style analysis for a client.

    Loads the latest StyleAnalysis, checks the cost ceiling, calls the deriver,
    stores RubricDimension records, and returns version + count + cost.
    """
    db = SessionLocal()
    try:
        # Load the latest style analysis for this client
        analysis = (
            db.query(StyleAnalysis)
            .filter(StyleAnalysis.client_id == client_id)
            .order_by(StyleAnalysis.version.desc())
            .first()
        )
        if not analysis:
            raise ValueError(f"No style analysis found for client {client_id}")

        # Pre-flight cost check (estimate ~0.01 USD per derivation)
        check_cost_ceiling(0.01, settings.cost_ceiling_usd, db)

        from app.rubric.deriver import derive_dimensions

        dimensions, cost_usd = derive_dimensions(analysis.analysis)

        # Determine next rubric_version
        max_version = (
            db.query(func.max(RubricDimension.rubric_version))
            .filter(RubricDimension.client_id == client_id)
            .scalar()
        )
        next_version = (max_version or 0) + 1

        # Store all dimension records
        for dim in dimensions:
            record = RubricDimension(
                client_id=client_id,
                rubric_version=next_version,
                name=dim["name"],
                label=dim["label"],
                description=dim["description"],
                weight=dim.get("weight", 1.0),
            )
            db.add(record)

        db.commit()

        return {
            "rubric_version": next_version,
            "dimensions": len(dimensions),
            "cost_usd": float(cost_usd),
        }
    finally:
        db.close()
