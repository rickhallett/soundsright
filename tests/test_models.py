import pytest

from app.models import Client, CorpusEntry


@pytest.mark.skipif(
    True,
    reason="Requires running PostgreSQL — skip until database is available",
)
class TestModelsWithDB:
    """Model tests that require a live PostgreSQL instance.

    These are skipped by default. Remove the skipif marker once
    a test database is provisioned.
    """

    def test_create_client(self, db_session):
        """Create a client and verify id, slug, default score_delta_threshold."""
        client = Client(
            name="Aura Enache",
            slug="aura-enache",
        )
        db_session.add(client)
        db_session.flush()

        assert client.id is not None
        assert client.slug == "aura-enache"
        assert client.score_delta_threshold == 3

    def test_create_corpus_entry(self, db_session, sample_client):
        """Create a corpus entry with client FK, verify embedding is None initially."""
        entry = CorpusEntry(
            client_id=sample_client.id,
            source_type="transcript",
            raw_text="Today we will practice the inner smile meditation.",
        )
        db_session.add(entry)
        db_session.flush()

        assert entry.id is not None
        assert entry.client_id == sample_client.id
        assert entry.source_type == "transcript"
        assert entry.embedding is None


class TestModelUnit:
    """Unit tests that verify model structure without a database."""

    def test_client_table_name(self):
        assert Client.__tablename__ == "clients"

    def test_corpus_entry_table_name(self):
        assert CorpusEntry.__tablename__ == "corpus_entries"

    def test_client_has_expected_columns(self):
        column_names = {c.name for c in Client.__table__.columns}
        expected = {"id", "name", "slug", "score_delta_threshold", "created_at"}
        assert expected == column_names

    def test_corpus_entry_has_expected_columns(self):
        column_names = {c.name for c in CorpusEntry.__table__.columns}
        expected = {"id", "client_id", "source_type", "raw_text", "embedding", "metadata", "created_at"}
        assert expected == column_names

    def test_client_default_score_delta_threshold(self):
        col = Client.__table__.columns["score_delta_threshold"]
        assert col.default.arg == 3
