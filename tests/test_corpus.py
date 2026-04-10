from app.models import CorpusEntry


def test_create_corpus_entry(app_client, sample_client):
    """POST a corpus entry and verify 201 + returned fields."""
    response = app_client.post(
        f"/api/corpus/{sample_client.slug}/entries",
        json={
            "source_type": "blog_post",
            "raw_text": "This is a sample blog post about wellness.",
            "metadata": {"author": "test"},
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["source_type"] == "blog_post"
    assert data["raw_text"] == "This is a sample blog post about wellness."
    assert data["metadata"] == {"author": "test"}
    assert data["client_id"] == str(sample_client.id)
    assert "id" in data
    assert "created_at" in data


def test_list_corpus_entries(app_client, sample_client, db_session):
    """Add an entry directly in DB, then GET the list and verify count."""
    entry = CorpusEntry(
        client_id=sample_client.id,
        source_type="email",
        raw_text="Hey there, just checking in on progress.",
        metadata_={},
    )
    db_session.add(entry)
    db_session.flush()

    response = app_client.get(f"/api/corpus/{sample_client.slug}/entries")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(e["raw_text"] == "Hey there, just checking in on progress." for e in data)


def test_create_corpus_entry_unknown_client(app_client):
    """POST to a nonexistent client slug returns 404."""
    response = app_client.post(
        "/api/corpus/nonexistent-slug/entries",
        json={
            "source_type": "blog_post",
            "raw_text": "This should fail.",
            "metadata": {},
        },
    )
    assert response.status_code == 404
