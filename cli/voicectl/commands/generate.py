from pathlib import Path

import click

from app.db import SessionLocal
from app.models import Client


@click.command("generate")
@click.argument("slug")
@click.option("--topic", type=str, help="Single topic to generate content for.")
@click.option("--topics", type=click.Path(exists=True, dir_okay=False), help="File with one topic per line.")
@click.option("--count", type=int, default=1, help="Artifacts per topic.")
def generate(slug: str, topic: str | None, topics: str | None, count: int):
    """Enqueue content generation tasks."""
    if not topic and not topics:
        click.echo("Error: provide --topic <topic> or --topics <file>.", err=True)
        raise SystemExit(1)

    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        topic_list: list[str] = []

        if topic:
            topic_list.append(topic)

        if topics:
            content = Path(topics).read_text(encoding="utf-8")
            for line in content.splitlines():
                line = line.strip()
                if line:
                    topic_list.append(line)

        from app.generator.tasks import generate_content_task

        enqueued = 0
        for t in topic_list:
            for _ in range(count):
                result = generate_content_task.delay(str(c.id), t)
                click.echo(f"Enqueued generate_content: topic='{t}' task_id={result.id}")
                enqueued += 1

        click.echo(f"Total tasks enqueued: {enqueued}")
    finally:
        db.close()
