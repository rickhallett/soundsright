from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Artifact, Client
from app.schemas import ArtifactOut, GenerateRequest

router = APIRouter(prefix="/api/generator", tags=["generator"])


def _get_client(slug: str, db: Session) -> Client:
    """Look up a client by slug or raise 404."""
    client = db.query(Client).filter(Client.slug == slug).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{slug}' not found",
        )
    return client


@router.get("/{slug}/artifacts", response_model=list[ArtifactOut])
def list_artifacts(
    slug: str,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List artifacts for a client, optionally filtered by status."""
    client = _get_client(slug, db)

    query = (
        db.query(Artifact)
        .filter(Artifact.client_id == client.id)
    )
    if status_filter is not None:
        query = query.filter(Artifact.status == status_filter)

    artifacts = query.order_by(Artifact.created_at.desc()).all()
    return artifacts


@router.post("/{slug}/generate", status_code=status.HTTP_202_ACCEPTED)
def trigger_generate(
    slug: str,
    payload: GenerateRequest,
    db: Session = Depends(get_db),
):
    """Enqueue a Celery task to generate content in the client's voice."""
    client = _get_client(slug, db)
    from app.generator.tasks import generate_content_task

    task = generate_content_task.delay(str(client.id), payload.prompt)
    return {"task_id": task.id}
