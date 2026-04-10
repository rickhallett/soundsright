from app.models import RubricDimension, StyleAnalysis


def test_list_dimensions_empty(app_client, sample_client):
    """GET dimensions for a client with no rubric dimensions returns empty list."""
    response = app_client.get(f"/api/rubric/{sample_client.slug}/dimensions")
    assert response.status_code == 200
    assert response.json() == []


def test_list_dimensions_with_data(app_client, sample_client, db_session):
    """Add a RubricDimension to DB, GET dimensions, verify returned."""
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

    response = app_client.get(f"/api/rubric/{sample_client.slug}/dimensions")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "tonal_warmth"
    assert data[0]["label"] == "Tonal Warmth"
    assert data[0]["rubric_version"] == 1
    assert data[0]["client_id"] == str(sample_client.id)


def test_rubric_history(app_client, sample_client, db_session):
    """Add a StyleAnalysis to DB, GET history, verify returned."""
    analysis = StyleAnalysis(
        client_id=sample_client.id,
        version=1,
        analysis={"tone_registers": ["warm", "conversational"]},
        model="claude-sonnet-4-20250514",
        cost_usd=0.005,
    )
    db_session.add(analysis)
    db_session.flush()

    response = app_client.get(f"/api/rubric/{sample_client.slug}/history")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["version"] == 1
    assert data[0]["analysis"]["tone_registers"] == ["warm", "conversational"]
    assert data[0]["client_id"] == str(sample_client.id)
