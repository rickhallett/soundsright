from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Artifact, RubricDimension, Score
from app.web.auth import validate_token

router = APIRouter(tags=["web"])
templates = Jinja2Templates(directory="app/web/templates")


@router.get("/score/{slug}", response_class=HTMLResponse)
def dashboard(request: Request, slug: str, token: str = None, db: Session = Depends(get_db)):
    """Dashboard showing unscored count and recent human scores."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token required",
        )
    client = validate_token(slug, token, db)

    unscored_count = (
        db.query(Artifact)
        .filter(Artifact.client_id == client.id, Artifact.status == "pending_score")
        .count()
    )

    recent_scores = (
        db.query(Score)
        .join(Artifact, Artifact.id == Score.artifact_id)
        .filter(Artifact.client_id == client.id, Score.scorer_type == "human")
        .order_by(Score.created_at.desc())
        .limit(10)
        .all()
    )

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "client": client,
            "token": token,
            "unscored_count": unscored_count,
            "recent_scores": recent_scores,
        },
    )


@router.get("/score/{slug}/artifacts", response_class=HTMLResponse)
def artifact_list(
    request: Request,
    slug: str,
    token: str = None,
    status_filter: str = "pending_score",
    page: int = 1,
    db: Session = Depends(get_db),
):
    """Paginated artifact list with status filter."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token required",
        )
    client = validate_token(slug, token, db)

    per_page = 20
    offset = (page - 1) * per_page

    query = db.query(Artifact).filter(Artifact.client_id == client.id)
    if status_filter:
        query = query.filter(Artifact.status == status_filter)

    total = query.count()
    artifacts = query.order_by(Artifact.created_at.desc()).offset(offset).limit(per_page).all()
    has_next = (offset + per_page) < total

    return templates.TemplateResponse(
        request,
        "artifacts.html",
        {
            "client": client,
            "token": token,
            "artifacts": artifacts,
            "status_filter": status_filter,
            "page": page,
            "has_next": has_next,
        },
    )


@router.get("/score/{slug}/artifact/{artifact_id}", response_class=HTMLResponse)
def score_artifact(
    request: Request,
    slug: str,
    artifact_id: str,
    token: str = None,
    db: Session = Depends(get_db),
):
    """Score an individual artifact -- shows rubric dimensions with sliders."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token required",
        )
    client = validate_token(slug, token, db)

    artifact = db.query(Artifact).filter(
        Artifact.id == artifact_id, Artifact.client_id == client.id
    ).first()
    if not artifact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found")

    dimensions = (
        db.query(RubricDimension)
        .filter(
            RubricDimension.client_id == client.id,
            RubricDimension.rubric_version == artifact.rubric_version,
        )
        .order_by(RubricDimension.name)
        .all()
    )

    return templates.TemplateResponse(
        request,
        "score.html",
        {
            "client": client,
            "token": token,
            "artifact": artifact,
            "dimensions": dimensions,
        },
    )


@router.post("/score/{slug}/artifact/{artifact_id}/submit", response_class=HTMLResponse)
async def submit_scores(
    request: Request,
    slug: str,
    artifact_id: str,
    token: str = None,
    db: Session = Depends(get_db),
):
    """Submit scores for an artifact via form data.

    Creates Score records, marks artifact as scored, triggers pair derivation,
    then loads the next unscored artifact or returns to dashboard.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token required",
        )
    client = validate_token(slug, token, db)

    artifact = db.query(Artifact).filter(
        Artifact.id == artifact_id, Artifact.client_id == client.id
    ).first()
    if not artifact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Artifact not found")

    form_data = await request.form()

    dimensions = (
        db.query(RubricDimension)
        .filter(
            RubricDimension.client_id == client.id,
            RubricDimension.rubric_version == artifact.rubric_version,
        )
        .all()
    )

    for dim in dimensions:
        field_name = f"score_{dim.id}"
        value = form_data.get(field_name)
        if value is not None:
            score = Score(
                artifact_id=artifact_id,
                dimension_id=str(dim.id),
                score=int(value),
                scorer_type="human",
                scorer_id=client.slug,
            )
            db.add(score)

    artifact.status = "scored"
    db.commit()

    # Trigger preference pair derivation
    from app.scorer.pairs import derive_preference_pairs

    derive_preference_pairs(db, str(artifact.client_id))

    # Load next unscored artifact
    next_artifact = (
        db.query(Artifact)
        .filter(Artifact.client_id == client.id, Artifact.status == "pending_score")
        .order_by(Artifact.created_at)
        .first()
    )

    if next_artifact:
        next_dimensions = (
            db.query(RubricDimension)
            .filter(
                RubricDimension.client_id == client.id,
                RubricDimension.rubric_version == next_artifact.rubric_version,
            )
            .order_by(RubricDimension.name)
            .all()
        )
        return templates.TemplateResponse(
            request,
            "score.html",
            {
                "client": client,
                "token": token,
                "artifact": next_artifact,
                "dimensions": next_dimensions,
                "success": "Score submitted successfully.",
            },
        )

    # No more unscored artifacts -- return to dashboard
    unscored_count = 0
    recent_scores = (
        db.query(Score)
        .join(Artifact, Artifact.id == Score.artifact_id)
        .filter(Artifact.client_id == client.id, Score.scorer_type == "human")
        .order_by(Score.created_at.desc())
        .limit(10)
        .all()
    )

    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "client": client,
            "token": token,
            "unscored_count": unscored_count,
            "recent_scores": recent_scores,
            "success": "All artifacts scored. Nice work.",
        },
    )


@router.get("/score/{slug}/history", response_class=HTMLResponse)
def score_history(request: Request, slug: str, token: str = None, db: Session = Depends(get_db)):
    """Score history -- list of scored artifacts with their human scores."""
    if not token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token required",
        )
    client = validate_token(slug, token, db)

    scored_artifacts = (
        db.query(Artifact)
        .filter(Artifact.client_id == client.id, Artifact.status == "scored")
        .order_by(Artifact.created_at.desc())
        .all()
    )

    # Load scores for each artifact
    artifact_scores = {}
    for art in scored_artifacts:
        scores = (
            db.query(Score)
            .join(RubricDimension, RubricDimension.id == Score.dimension_id)
            .filter(Score.artifact_id == art.id, Score.scorer_type == "human")
            .all()
        )
        artifact_scores[str(art.id)] = scores

    return templates.TemplateResponse(
        request,
        "history.html",
        {
            "client": client,
            "token": token,
            "scored_artifacts": scored_artifacts,
            "artifact_scores": artifact_scores,
        },
    )
