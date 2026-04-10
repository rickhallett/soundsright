import click
from sqlalchemy import func

from app.db import SessionLocal
from app.models import Artifact, Client, StyleAnalysis


@click.command("cost")
@click.argument("slug")
@click.option("--by", "breakdown", type=click.Choice(["stage"]), default=None, help="Break down by stage.")
def cost(slug: str, breakdown: str | None):
    """Show total cost or breakdown by stage for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        analysis_cost = (
            db.query(func.coalesce(func.sum(StyleAnalysis.cost_usd), 0))
            .filter(StyleAnalysis.client_id == c.id)
            .scalar()
        )

        generation_cost = (
            db.query(func.coalesce(func.sum(Artifact.cost_usd), 0))
            .filter(Artifact.client_id == c.id)
            .scalar()
        )

        total = float(analysis_cost) + float(generation_cost)

        if breakdown == "stage":
            click.echo(f"Analysis:   ${float(analysis_cost):.4f}")
            click.echo(f"Generation: ${float(generation_cost):.4f}")
            click.echo(f"Total:      ${total:.4f}")
        else:
            click.echo(f"Total cost for '{slug}': ${total:.4f}")
    finally:
        db.close()
