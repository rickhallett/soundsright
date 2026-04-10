from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Artifact, Client, PreferencePair, Score
from app.schemas import PreferencePairOut, ScoreOut, ScoreSubmission

router = APIRouter(prefix="/api/scorer", tags=["scorer"])


def _get_client(slug: str, db: Session) -> Client:
    """Look up a client by slug or raise 404."""
    client = db.query(Client).filter(Client.slug == slug).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{slug}' not found",
        )
    return client


def _get_artifact(artifact_id: str, db: Session) -> Artifact:
    """Look up an artifact by ID or raise 404."""
    artifact = db.query(Artifact).filter(Artifact.id == artifact_id).first()
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Artifact '{artifact_id}' not found",
        )
    return artifact


@router.get(
    "/artifacts/{artifact_id}/scores",
    response_model=list[ScoreOut],
)
def list_scores(artifact_id: str, db: Session = Depends(get_db)):
    """List all scores for an artifact."""
    _get_artifact(artifact_id, db)
    scores = (
        db.query(Score)
        .filter(Score.artifact_id == artifact_id)
        .order_by(Score.created_at)
        .all()
    )
    return scores


@router.post(
    "/artifacts/{artifact_id}/scores",
    response_model=list[ScoreOut],
    status_code=status.HTTP_201_CREATED,
)
def submit_scores(
    artifact_id: str,
    payload: ScoreSubmission,
    db: Session = Depends(get_db),
):
    """Submit human scores for an artifact.

    Creates Score records with scorer_type='human' and scorer_id set
    to the client's slug. Sets artifact status to 'scored' and
    triggers preference pair derivation.
    """
    artifact = _get_artifact(artifact_id, db)

    # Look up the client to get the slug for scorer_id
    client = db.query(Client).filter(Client.id == artifact.client_id).first()

    created_scores = []
    for sc in payload.scores:
        score = Score(
            artifact_id=artifact_id,
            dimension_id=str(sc.dimension_id),
            score=sc.score,
            scorer_type="human",
            scorer_id=client.slug,
        )
        db.add(score)
        created_scores.append(score)

    # Mark artifact as scored
    artifact.status = "scored"
    db.commit()

    for s in created_scores:
        db.refresh(s)

    # Trigger preference pair derivation
    from app.scorer.pairs import derive_preference_pairs

    derive_preference_pairs(db, str(artifact.client_id))

    return created_scores


@router.get(
    "/{slug}/preference-pairs",
    response_model=list[PreferencePairOut],
)
def list_preference_pairs(slug: str, db: Session = Depends(get_db)):
    """List preference pairs for a client."""
    client = _get_client(slug, db)
    pairs = (
        db.query(PreferencePair)
        .filter(PreferencePair.client_id == client.id)
        .order_by(PreferencePair.created_at)
        .all()
    )
    return pairs
