from app.models import Artifact


def test_list_artifacts_empty(app_client, sample_client):
    """GET artifacts for a client with none returns an empty list."""
    resp = app_client.get(f"/api/generator/{sample_client.slug}/artifacts")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_artifacts_with_data(app_client, sample_client, db_session):
    """GET artifacts returns artifacts that exist for the client."""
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

    resp = app_client.get(f"/api/generator/{sample_client.slug}/artifacts")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["prompt"] == "Write about morning routines"
    assert data[0]["generated_text"] == "The dawn breaks gently..."
    assert data[0]["status"] == "pending_score"


def test_list_artifacts_filter_by_status(app_client, sample_client, db_session):
    """GET artifacts with status filter returns only matching artifacts."""
    a1 = Artifact(
        client_id=sample_client.id,
        prompt="Topic A",
        generated_text="Content A",
        model="claude-sonnet-4-20250514",
        rubric_version=1,
        status="pending_score",
        cost_usd=0.003,
    )
    a2 = Artifact(
        client_id=sample_client.id,
        prompt="Topic B",
        generated_text="Content B",
        model="claude-sonnet-4-20250514",
        rubric_version=1,
        status="scored",
        cost_usd=0.004,
    )
    db_session.add_all([a1, a2])
    db_session.flush()

    resp = app_client.get(
        f"/api/generator/{sample_client.slug}/artifacts",
        params={"status_filter": "pending_score"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["status"] == "pending_score"
    assert data[0]["prompt"] == "Topic A"
