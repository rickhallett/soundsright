"""
Integration test: exercises the full pipeline with mocked LLM calls.
Requires Postgres + Redis running.
"""
from app.models import (
    Artifact,
    Client,
    CorpusEntry,
    PreferencePair,
    RubricDimension,
    Score,
    StyleAnalysis,
)


def test_full_pipeline(db_session):
    """Ingest -> analyse -> derive rubric -> score -> preference pairs."""
    # 1. Create client
    client = Client(name="Test Creator", slug="test-creator")
    db_session.add(client)
    db_session.commit()
    db_session.refresh(client)

    # 2. Ingest corpus entries
    for text in [
        "The breath moves before the body moves. In stillness, we find the origin.",
        "When you practice skin breathing, you are not doing. You are allowing.",
        "Qi Gong is not exercise. It is a conversation with your nervous system.",
    ]:
        db_session.add(
            CorpusEntry(client_id=client.id, source_type="text", raw_text=text)
        )
    db_session.commit()

    # 3. Style analysis (mocked -- no LLM call, just store the result)
    analysis = StyleAnalysis(
        client_id=client.id,
        version=1,
        analysis={
            "tone_registers": [{"register": "meditative", "description": "Soft, unhurried"}],
            "vocabulary_signatures": ["breath", "stillness", "origin", "allowing"],
            "domain_terminology": ["Qi Gong", "skin breathing", "nervous system"],
            "cadence_patterns": "Short declarative sentences. Pause-heavy rhythm.",
            "warmth_authority_ratio": "70% warmth, 30% authority",
        },
        model="test",
        cost_usd=0.01,
    )
    db_session.add(analysis)
    db_session.commit()

    # 4. Derive rubric dimensions (manually for test)
    dims = [
        RubricDimension(
            client_id=client.id,
            rubric_version=1,
            name="vocabulary_fidelity",
            label="Vocabulary Fidelity",
            description="Uses the client's actual words",
        ),
        RubricDimension(
            client_id=client.id,
            rubric_version=1,
            name="tone_match",
            label="Tone Match",
            description="Warmth-to-authority ratio matches",
        ),
    ]
    db_session.add_all(dims)
    db_session.commit()
    for d in dims:
        db_session.refresh(d)

    # 5. Create artifacts (simulating generation)
    good_artifact = Artifact(
        client_id=client.id,
        prompt="morning routine",
        generated_text="Begin with three breaths. Feel the stillness before you move.",
        model="test",
        rubric_version=1,
    )
    bad_artifact = Artifact(
        client_id=client.id,
        prompt="morning routine",
        generated_text="Start your day with an energizing workout to unlock your potential!",
        model="test",
        rubric_version=1,
    )
    db_session.add_all([good_artifact, bad_artifact])
    db_session.commit()
    db_session.refresh(good_artifact)
    db_session.refresh(bad_artifact)

    # 6. Score artifacts (human scores)
    for dim in dims:
        db_session.add(Score(artifact_id=good_artifact.id, dimension_id=dim.id, score=9, scorer_type="human", scorer_id="test-creator"))
        db_session.add(Score(artifact_id=bad_artifact.id, dimension_id=dim.id, score=2, scorer_type="human", scorer_id="test-creator"))
    good_artifact.status = "scored"
    bad_artifact.status = "scored"
    db_session.commit()

    # 7. Derive preference pairs
    from app.scorer.pairs import derive_preference_pairs
    new_pairs = derive_preference_pairs(db_session, str(client.id))
    assert new_pairs == 1  # 9 avg vs 2 avg, delta = 7 > threshold 3

    # 8. Verify the pair
    pair = db_session.query(PreferencePair).filter(PreferencePair.client_id == client.id).first()
    assert pair is not None
    assert pair.chosen_id == good_artifact.id
    assert pair.rejected_id == bad_artifact.id
    assert pair.derived_from == "human_scores"
