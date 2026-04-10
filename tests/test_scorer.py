from app.models import Artifact, RubricDimension, Score


def test_list_scores_empty(app_client, sample_client, db_session):
    """GET scores for an artifact with no scores returns an empty list."""
    artifact = Artifact(
        client_id=sample_client.id,
        prompt="Write about morning routines",
        generated_text="The dawn breaks gently...",
        model="claude-sonnet-4-20250514",
        rubric_version=1,
        status="pending_score",
        cost_usd=0.005,
    )
    db_session.add(artifact)
    db_session.flush()

    resp = app_client.get(f"/api/scorer/artifacts/{artifact.id}/scores")
    assert resp.status_code == 200
    assert resp.json() == []


def test_submit_scores(app_client, sample_client, db_session):
    """POST scores for an artifact creates Score records and returns 201."""
    artifact = Artifact(
        client_id=sample_client.id,
        prompt="Write about morning routines",
        generated_text="The dawn breaks gently...",
        model="claude-sonnet-4-20250514",
        rubric_version=1,
        status="pending_score",
        cost_usd=0.005,
    )
    db_session.add(artifact)
    db_session.flush()

    dim = RubricDimension(
        client_id=sample_client.id,
        rubric_version=1,
        name="tonal_warmth",
        label="Tonal Warmth",
        description="Measures the warmth and approachability of the writing tone.",
        weight=1.0,
    )
    db_session.add(dim)
    db_session.flush()

    payload = {
        "scores": [
            {"dimension_id": str(dim.id), "score": 8},
        ],
        "feedback": "Solid tone match.",
    }

    resp = app_client.post(
        f"/api/scorer/artifacts/{artifact.id}/scores",
        json=payload,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert len(data) == 1
    assert data[0]["score"] == 8
    assert data[0]["dimension_id"] == str(dim.id)
    assert data[0]["scorer_type"] == "human"
    assert data[0]["scorer_id"] == sample_client.slug
