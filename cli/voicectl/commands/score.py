import json

import click
from sqlalchemy import func

from app.db import SessionLocal
from app.models import Artifact, Client, PreferencePair, Score


@click.group()
def score():
    """Score operations."""
    pass


@score.command("auto")
@click.argument("slug")
def score_auto(slug: str):
    """Enqueue auto-scoring for all pending_score artifacts."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        artifacts = (
            db.query(Artifact)
            .filter(
                Artifact.client_id == c.id,
                Artifact.status == "pending_score",
            )
            .all()
        )

        if not artifacts:
            click.echo("No pending_score artifacts found.")
            return

        from app.scorer.tasks import auto_score

        for a in artifacts:
            result = auto_score.delay(str(a.id))
            click.echo(f"Enqueued auto_score: artifact={a.id} task_id={result.id}")

        click.echo(f"Total: {len(artifacts)} tasks enqueued.")
    finally:
        db.close()


@score.command("list")
@click.argument("slug")
def score_list(slug: str):
    """Show scored artifacts with average human score."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        artifacts = (
            db.query(Artifact)
            .filter(Artifact.client_id == c.id)
            .order_by(Artifact.created_at)
            .all()
        )

        if not artifacts:
            click.echo("No artifacts found.")
            return

        for a in artifacts:
            avg_score = (
                db.query(func.avg(Score.score))
                .filter(Score.artifact_id == a.id)
                .scalar()
            )
            avg_str = f"{float(avg_score):.1f}" if avg_score is not None else "n/a"
            prompt_preview = a.prompt[:50].replace("\n", " ")
            click.echo(
                f"{a.id}\tstatus={a.status}\tavg_score={avg_str}\t"
                f"prompt='{prompt_preview}'"
            )
    finally:
        db.close()


@score.command("export")
@click.argument("slug")
@click.option("--format", "fmt", default="pairs", help="Export format (pairs).")
def score_export(slug: str, fmt: str):
    """Export preference pairs as JSONL."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        pairs = (
            db.query(PreferencePair)
            .filter(PreferencePair.client_id == c.id)
            .order_by(PreferencePair.created_at)
            .all()
        )

        if not pairs:
            click.echo("No preference pairs found.", err=True)
            return

        for p in pairs:
            chosen = db.query(Artifact).filter(Artifact.id == p.chosen_id).first()
            rejected = db.query(Artifact).filter(Artifact.id == p.rejected_id).first()

            record = {
                "chosen": chosen.generated_text if chosen else "",
                "rejected": rejected.generated_text if rejected else "",
                "prompt": chosen.prompt if chosen else "",
                "derived_from": p.derived_from,
            }
            click.echo(json.dumps(record))
    finally:
        db.close()
