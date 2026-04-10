from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import AuthToken, Client


def validate_token(slug: str, token: str, db: Session) -> Client:
    """Validate a scoring token and return the associated client.

    Raises HTTPException(403) if the token is missing, revoked, or expired.
    """
    auth_token = (
        db.query(AuthToken)
        .join(Client, Client.id == AuthToken.client_id)
        .filter(Client.slug == slug, AuthToken.token == token)
        .first()
    )

    if not auth_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing token",
        )

    if auth_token.revoked_at is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token has been revoked",
        )

    now = datetime.now(timezone.utc)
    expires = auth_token.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token has expired",
        )

    return db.query(Client).filter(Client.id == auth_token.client_id).first()
