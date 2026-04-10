from pathlib import Path

import click

from app.db import SessionLocal
from app.models import Client, CorpusEntry


@click.group()
def corpus():
    """Corpus management."""
    pass


@corpus.command("ingest")
@click.argument("slug")
@click.option("--source", type=click.Path(exists=True, file_okay=False), help="Directory of .txt/.md files.")
@click.option("--text", type=str, help="Single text to ingest.")
def corpus_ingest(slug: str, source: str | None, text: str | None):
    """Ingest corpus entries from a directory or single text."""
    if not source and not text:
        click.echo("Error: provide --source <dir> or --text <text>.", err=True)
        raise SystemExit(1)

    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        texts: list[tuple[str, str]] = []  # (source_type, raw_text)

        if source:
            source_path = Path(source)
            for pattern in ("*.txt", "*.md"):
                for f in sorted(source_path.glob(pattern)):
                    content = f.read_text(encoding="utf-8").strip()
                    if content:
                        texts.append((f.name, content))

        if text:
            texts.append(("inline", text))

        if not texts:
            click.echo("No content found to ingest.")
            return

        from app.embed import embed_text

        count = 0
        for source_type, raw_text in texts:
            try:
                embedding = embed_text(raw_text)
            except Exception:
                embedding = None

            entry = CorpusEntry(
                client_id=c.id,
                source_type=source_type,
                raw_text=raw_text,
                embedding=embedding,
            )
            db.add(entry)
            count += 1

        db.commit()
        click.echo(f"Ingested {count} entries for '{slug}'.")
    finally:
        db.close()


@corpus.command("list")
@click.argument("slug")
def corpus_list(slug: str):
    """Show corpus entry count and previews for a client."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        entries = (
            db.query(CorpusEntry)
            .filter(CorpusEntry.client_id == c.id)
            .order_by(CorpusEntry.created_at)
            .all()
        )

        click.echo(f"Corpus entries: {len(entries)}")
        for e in entries:
            preview = e.raw_text[:80].replace("\n", " ")
            click.echo(f"  [{e.source_type}] {preview}...")
    finally:
        db.close()


@corpus.command("analyse")
@click.argument("slug")
def corpus_analyse(slug: str):
    """Enqueue corpus analysis Celery task."""
    db = SessionLocal()
    try:
        c = db.query(Client).filter(Client.slug == slug).first()
        if not c:
            click.echo(f"Error: client '{slug}' not found.", err=True)
            raise SystemExit(1)

        from app.corpus.tasks import analyse_corpus

        result = analyse_corpus.delay(str(c.id))
        click.echo(f"Enqueued analyse_corpus task: {result.id}")
    finally:
        db.close()
