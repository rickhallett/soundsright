import json

import anthropic

from app.config import settings
from app.cost import record_cost
from app.embed import embed_text
from app.models import Artifact, CorpusEntry, StyleAnalysis

from sqlalchemy.orm import Session


def retrieve_few_shot_examples(
    db: Session, client_id, topic: str, limit: int = 5
) -> list[str]:
    """Retrieve semantically similar corpus entries and scored artifacts.

    Embeds the topic, then queries corpus_entries and artifacts ordered by
    cosine distance to the topic embedding via pgvector.
    """
    topic_embedding = embed_text(topic)

    # Corpus entries: closest to topic by embedding
    corpus_rows = (
        db.query(CorpusEntry)
        .filter(
            CorpusEntry.client_id == client_id,
            CorpusEntry.embedding.isnot(None),
        )
        .order_by(CorpusEntry.embedding.cosine_distance(topic_embedding))
        .limit(limit)
        .all()
    )

    # Scored artifacts: closest to topic by embedding
    artifact_rows = (
        db.query(Artifact)
        .filter(
            Artifact.client_id == client_id,
            Artifact.status == "scored",
            Artifact.embedding.isnot(None),
        )
        .order_by(Artifact.embedding.cosine_distance(topic_embedding))
        .limit(3)
        .all()
    )

    examples = [row.raw_text for row in corpus_rows]
    examples += [row.generated_text for row in artifact_rows]
    return examples


def generate_content(
    db: Session, client_id, topic: str
) -> tuple[str, float]:
    """Generate content in the client's voice using style-conditioned RAG.

    Retrieves few-shot examples, loads the latest style analysis,
    constructs a system prompt, and calls Anthropic for generation.
    Returns (generated_text, cost_usd).
    """
    # Load latest style analysis
    style = (
        db.query(StyleAnalysis)
        .filter(StyleAnalysis.client_id == client_id)
        .order_by(StyleAnalysis.version.desc())
        .first()
    )
    if not style:
        raise ValueError(f"No style analysis found for client {client_id}")

    # Retrieve few-shot examples via semantic search
    examples = retrieve_few_shot_examples(db, client_id, topic)

    # Build the style-conditioned system prompt
    examples_block = "\n\n---\n\n".join(examples) if examples else "(no examples available)"
    style_json = json.dumps(style.analysis, indent=2)

    system_prompt = (
        "You are a ghostwriter. Your job is to write new content that is "
        "indistinguishable from the original author's voice.\n\n"
        "## Style Analysis\n"
        f"{style_json}\n\n"
        "## Reference Examples\n"
        f"{examples_block}\n\n"
        "## Rules\n"
        "- Match the author's vocabulary, cadence, and tone exactly.\n"
        "- No generic filler. No wellness slop. No corporate platitudes.\n"
        "- Write as if the author themselves typed every word.\n"
        "- Output ONLY the content. No preamble, no sign-off, no meta-commentary."
    )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.generation_model,
        max_tokens=2048,
        system=system_prompt,
        messages=[{"role": "user", "content": topic}],
    )

    generated_text = response.content[0].text
    cost_usd = record_cost(
        db,
        settings.generation_model,
        response.usage.input_tokens,
        response.usage.output_tokens,
    )

    return generated_text, cost_usd
