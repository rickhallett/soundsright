from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Client, CorpusEntry
from app.schemas import CorpusEntryCreate, CorpusEntryOut

router = APIRouter(prefix="/api/corpus", tags=["corpus"])


def _entry_to_dict(entry: CorpusEntry) -> dict:
    """Convert ORM object to dict, avoiding the SQLAlchemy metadata name collision."""
    return {
        "id": entry.id,
        "client_id": entry.client_id,
        "source_type": entry.source_type,
        "raw_text": entry.raw_text,
        "metadata": entry.metadata_,
        "created_at": entry.created_at,
    }


def _get_client(slug: str, db: Session) -> Client:
    """Look up a client by slug or raise 404."""
    client = db.query(Client).filter(Client.slug == slug).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client '{slug}' not found",
        )
    return client


@router.post("/{slug}/entries", response_model=CorpusEntryOut, status_code=status.HTTP_201_CREATED)
def create_corpus_entry(slug: str, payload: CorpusEntryCreate, db: Session = Depends(get_db)):
    """Ingest a single corpus entry for the given client."""
    client = _get_client(slug, db)
    entry = CorpusEntry(
        client_id=client.id,
        source_type=payload.source_type,
        raw_text=payload.raw_text,
        metadata_=payload.metadata_,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _entry_to_dict(entry)


@router.get("/{slug}/entries", response_model=list[CorpusEntryOut])
def list_corpus_entries(slug: str, db: Session = Depends(get_db)):
    """Return all corpus entries for the given client."""
    client = _get_client(slug, db)
    entries = db.query(CorpusEntry).filter(CorpusEntry.client_id == client.id).all()
    return [_entry_to_dict(e) for e in entries]


@router.post("/{slug}/analyse", status_code=status.HTTP_202_ACCEPTED)
def trigger_analysis(slug: str, db: Session = Depends(get_db)):
    """Enqueue a Celery task to run style analysis on the client's corpus."""
    client = _get_client(slug, db)
    from app.corpus.tasks import analyse_corpus

    task = analyse_corpus.delay(str(client.id))
    return {"task_id": task.id}
