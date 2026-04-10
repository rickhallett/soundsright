import click
from sqlalchemy import func

from app.db import SessionLocal
from app.models import Client, RubricDimension, StyleAnalysis


@click.group()
def rubric():
    """Rubric management."""
    pass


@rubric.command("derive")
@click.argument("slug")
def rubric_derive(slug: str):
    """Enqueue rubric derivation Celery task."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        from app.rubric.tasks import derive_rubric

        result = derive_rubric.delay(str(c.id))
        click.echo(f"Enqueued derive_rubric task: {result.id}")
    finally:
        db.close()


@rubric.command("show")
@click.argument("slug")
def rubric_show(slug: str):
    """Show latest rubric dimensions for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        max_version = (
            db.query(func.max(RubricDimension.rubric_version))
            .filter(RubricDimension.client_id == c.id)
            .scalar()
        )

        if not max_version:
            click.echo("No rubric dimensions found.")
            return

        dimensions = (
            db.query(RubricDimension)
            .filter(
                RubricDimension.client_id == c.id,
                RubricDimension.rubric_version == max_version,
            )
            .order_by(RubricDimension.name)
            .all()
        )

        click.echo(f"Rubric v{max_version} ({len(dimensions)} dimensions):")
        for d in dimensions:
            click.echo(f"  {d.name} [{d.label}] (weight={d.weight})")
            click.echo(f"    {d.description}")
    finally:
        db.close()


@rubric.command("history")
@click.argument("slug")
def rubric_history(slug: str):
    """Show style analysis version history for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        analyses = (
            db.query(StyleAnalysis)
            .filter(StyleAnalysis.client_id == c.id)
            .order_by(StyleAnalysis.version)
            .all()
        )

        if not analyses:
            click.echo("No style analyses found.")
            return

        for a in analyses:
            click.echo(
                f"v{a.version}\tmodel={a.model}\tcost=${float(a.cost_usd):.4f}\t"
                f"created={a.created_at.isoformat()}"
            )
    finally:
        db.close()
