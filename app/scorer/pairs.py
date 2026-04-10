from itertools import combinations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Artifact, PreferencePair, Score


def derive_preference_pairs(db: Session, client_id: str) -> int:
    """Derive preference pairs from human-scored artifacts.

    For each pair of artifacts where the average human score delta
    exceeds the client's threshold, create a PreferencePair record
    with the higher-scored artifact as chosen and the lower as rejected.

    Returns the count of new pairs created.
    """
    from app.models import Client

    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise ValueError(f"Client {client_id} not found")

    threshold = client.score_delta_threshold

    # Query all artifacts with their average HUMAN score
    scored = (
        db.query(
            Artifact.id,
            func.avg(Score.score).label("avg_score"),
        )
        .join(Score, Score.artifact_id == Artifact.id)
        .filter(
            Artifact.client_id == client_id,
            Score.scorer_type == "human",
        )
        .group_by(Artifact.id)
        .all()
    )

    if len(scored) < 2:
        return 0

    # Build set of existing pairs to avoid duplicates
    existing = set()
    existing_rows = (
        db.query(PreferencePair.chosen_id, PreferencePair.rejected_id)
        .filter(PreferencePair.client_id == client_id)
        .all()
    )
    for row in existing_rows:
        existing.add((str(row.chosen_id), str(row.rejected_id)))

    new_count = 0
    for a, b in combinations(scored, 2):
        a_id, a_avg = str(a.id), float(a.avg_score)
        b_id, b_avg = str(b.id), float(b.avg_score)
        delta = abs(a_avg - b_avg)

        if delta < threshold:
            continue

        if a_avg >= b_avg:
            chosen_id, rejected_id = a_id, b_id
        else:
            chosen_id, rejected_id = b_id, a_id

        if (chosen_id, rejected_id) in existing:
            continue

        pair = PreferencePair(
            client_id=client_id,
            chosen_id=chosen_id,
            rejected_id=rejected_id,
            derived_from="human_scores",
        )
        db.add(pair)
        existing.add((chosen_id, rejected_id))
        new_count += 1

    if new_count > 0:
        db.commit()

    return new_count
