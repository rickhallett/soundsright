import secrets
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.models import AuthToken, Client


def _create_token(db_session: Session, client: Client, days: int = 30) -> AuthToken:
    """Create an auth token for testing."""
    token = AuthToken(
        client_id=client.id,
        token=secrets.token_urlsafe(32),
        expires_at=datetime.now(timezone.utc) + timedelta(days=days),
    )
    db_session.add(token)
    db_session.flush()
    return token


def test_score_page_requires_token(app_client, sample_client):
    """GET /score/{slug} without token returns 403."""
    resp = app_client.get(f"/score/{sample_client.slug}")
    assert resp.status_code in (401, 403, 422)


def test_score_page_with_valid_token(app_client, db_session, sample_client):
    """GET /score/{slug} with a valid token returns 200."""
    token = _create_token(db_session, sample_client)
    resp = app_client.get(
        f"/score/{sample_client.slug}",
        params={"token": token.token},
    )
    assert resp.status_code == 200
    assert sample_client.name in resp.text


def test_score_page_with_expired_token(app_client, db_session, sample_client):
    """GET /score/{slug} with an expired token returns 403."""
    token = _create_token(db_session, sample_client, days=-1)
    resp = app_client.get(
        f"/score/{sample_client.slug}",
        params={"token": token.token},
    )
    assert resp.status_code in (401, 403)


def test_score_page_with_revoked_token(app_client, db_session, sample_client):
    """GET /score/{slug} with a revoked token returns 403."""
    token = _create_token(db_session, sample_client)
    token.revoked_at = datetime.now(timezone.utc)
    db_session.flush()

    resp = app_client.get(
        f"/score/{sample_client.slug}",
        params={"token": token.token},
    )
    assert resp.status_code in (401, 403)
