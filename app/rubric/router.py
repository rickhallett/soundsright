from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Client, RubricDimension, StyleAnalysis
from app.schemas import RubricDimensionOut, StyleAnalysisOut

router = APIRouter(prefix="/api/rubric", tags=["rubric"])


def _get_client(slug: str, db: Session) -> Client:
    """Look up a client by slug or raise 404."""
    client = db.query(Client).filter(Client.slug == slug).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{slug}' not found",
        )
    return client


@router.get("/{slug}/dimensions", response_model=list[RubricDimensionOut])
def list_dimensions(slug: str, version: Optional[int] = None, db: Session = Depends(get_db)):
    """List rubric dimensions for a client.

    If no version is specified, returns only the latest version's dimensions.
    """
    client = _get_client(slug, db)

    if version is None:
        # Find the latest rubric_version for this client
        max_version = (
            db.query(func.max(RubricDimension.rubric_version))
            .filter(RubricDimension.client_id == client.id)
            .scalar()
        )
        if max_version is None:
            return []
        version = max_version

    dimensions = (
        db.query(RubricDimension)
        .filter(
            RubricDimension.client_id == client.id,
            RubricDimension.rubric_version == version,
        )
        .all()
    )
    return dimensions


@router.get("/{slug}/history", response_model=list[StyleAnalysisOut])
def list_history(slug: str, db: Session = Depends(get_db)):
    """List all style analyses for a client, ordered by version descending."""
    client = _get_client(slug, db)
    analyses = (
        db.query(StyleAnalysis)
        .filter(StyleAnalysis.client_id == client.id)
        .order_by(StyleAnalysis.version.desc())
        .all()
    )
    return analyses


@router.post("/{slug}/derive", status_code=status.HTTP_202_ACCEPTED)
def trigger_derive(slug: str, db: Session = Depends(get_db)):
    """Enqueue a Celery task to derive rubric dimensions from style analysis."""
    client = _get_client(slug, db)
    from app.rubric.tasks import derive_rubric

    task = derive_rubric.delay(str(client.id))
    return {"task_id": task.id}
