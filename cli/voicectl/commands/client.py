import secrets
from datetime import datetime, timedelta, timezone

import click

from app.db import SessionLocal
from app.models import AuthToken, Client


@click.group()
def client():
    """Client management."""
    pass


@client.command("add")
@click.argument("name")
@click.option("--slug", required=True, help="URL-safe client slug.")
def client_add(name: str, slug: str):
    """Create a new client."""
    db = SessionLocal()
    try:
        existing = db.query(Client).filter(Client.slug == slug).first()
        if existing:
            click.echo(f"Error: client with slug '{slug}' already exists.", err=True)
            raise SystemExit(1)

        c = Client(name=name, slug=slug)
        db.add(c)
        db.commit()
        db.refresh(c)
        click.echo(f"Created client: {c.slug} ({c.name}) id={c.id}")
    finally:
        db.close()


@client.command("list")
def client_list():
    """List all clients."""
    db = SessionLocal()
    try:
        clients = db.query(Client).order_by(Client.created_at).all()
        if not clients:
            click.echo("No clients found.")
            return
        for c in clients:
            click.echo(f"{c.slug}\t{c.name}")
    finally:
        db.close()


@client.command("token")
@click.argument("slug")
@click.option("--days", default=30, help="Token expiry in days.")
def client_token(slug: str, days: int):
    """Generate an auth token for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        token_value = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(days=days)

        token = AuthToken(
            client_id=c.id,
            token=token_value,
            expires_at=expires_at,
        )
        db.add(token)
        db.commit()
        db.refresh(token)

        click.echo(f"Token:   {token_value}")
        click.echo(f"URL:     /api/v1?token={token_value}")
        click.echo(f"Expires: {expires_at.isoformat()}")
    finally:
        db.close()


@client.command("token-revoke")
@click.argument("token")
def client_token_revoke(token: str):
    """Revoke an auth token."""
    db = SessionLocal()
    try:
        t = db.query(AuthToken).filter(AuthToken.token == token).first()
        if not t:
            click.echo(f"Error: token not found.", err=True)
            raise SystemExit(1)

        t.revoked_at = datetime.now(timezone.utc)
        db.commit()
        click.echo(f"Token revoked at {t.revoked_at.isoformat()}")
    finally:
        db.close()


@client.command("token-list")
@click.argument("slug")
def client_token_list(slug: str):
    """List active (non-expired, non-revoked) tokens for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        now = datetime.now(timezone.utc)
        tokens = (
            db.query(AuthToken)
            .filter(
                AuthToken.client_id == c.id,
                AuthToken.expires_at > now,
                AuthToken.revoked_at.is_(None),
            )
            .order_by(AuthToken.created_at)
            .all()
        )

        if not tokens:
            click.echo("No active tokens.")
            return

        for t in tokens:
            click.echo(f"{t.token}\texpires={t.expires_at.isoformat()}")
    finally:
        db.close()
