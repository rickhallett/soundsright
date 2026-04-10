from app.celery_app import celery
from app.config import settings
from app.cost import check_cost_ceiling
from app.db import SessionLocal
from app.models import CorpusEntry, StyleAnalysis

from sqlalchemy import func


@celery.task(name="analyse_corpus", queue="corpus")
def analyse_corpus(client_id: str) -> dict:
    """Run LLM style analysis on all corpus entries for a client.

    Loads entries, checks the cost ceiling, calls the analyser,
    stores a new StyleAnalysis record, and returns version + cost.
    """
    db = SessionLocal()
    try:
        entries = (
            db.query(CorpusEntry)
            .filter(CorpusEntry.client_id == client_id)
            .all()
        )
        if not entries:
            raise ValueError(f"No corpus entries found for client {client_id}")

        corpus_texts = [e.raw_text for e in entries]

        # Pre-flight cost check (estimate ~0.01 USD per analysis)
        check_cost_ceiling(0.01, settings.cost_ceiling_usd, db)

        from app.corpus.analyser import analyse_style

        analysis, cost_usd = analyse_style(corpus_texts)

        # Determine next version number
        max_version = (
            db.query(func.max(StyleAnalysis.version))
            .filter(StyleAnalysis.client_id == client_id)
            .scalar()
        )
        next_version = (max_version or 0) + 1

        record = StyleAnalysis(
            client_id=client_id,
            version=next_version,
            analysis=analysis,
            model=settings.analysis_model,
            cost_usd=cost_usd,
        )
        db.add(record)
        db.commit()

        return {"version": next_version, "cost_usd": float(cost_usd)}
    finally:
        db.close()
