from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Artifact, StyleAnalysis

# Approximate per-1M-token pricing (USD) by model family.
_PRICING = {
    "claude-sonnet-4-20250514": {"input": 3.00, "output": 15.00},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
    "text-embedding-3-small": {"input": 0.02, "output": 0.00},
    "gpt-4o": {"input": 2.50, "output": 10.00},
}

_DEFAULT_PRICING = {"input": 3.00, "output": 15.00}


def _get_cumulative_cost(db: Session) -> float:
    """Sum all cost_usd from artifacts and style_analyses."""
    artifact_cost = db.query(func.coalesce(func.sum(Artifact.cost_usd), 0)).scalar()
    analysis_cost = db.query(func.coalesce(func.sum(StyleAnalysis.cost_usd), 0)).scalar()
    return float(artifact_cost) + float(analysis_cost)


def check_cost_ceiling(estimated_cost: float, ceiling: float, db: Session) -> None:
    """Raise RuntimeError if cumulative + estimated cost exceeds the ceiling."""
    cumulative = _get_cumulative_cost(db)
    if cumulative + estimated_cost > ceiling:
        raise RuntimeError(
            f"Cost ceiling exceeded: cumulative ${cumulative:.4f} + "
            f"estimated ${estimated_cost:.4f} = ${cumulative + estimated_cost:.4f} "
            f"> ceiling ${ceiling:.2f}"
        )


def record_cost(db: Session, model_name: str, input_tokens: int, output_tokens: int) -> float:
    """Calculate USD cost from token counts using approximate per-1M-token pricing."""
    pricing = _PRICING.get(model_name, _DEFAULT_PRICING)
    cost = (input_tokens / 1_000_000) * pricing["input"] + (output_tokens / 1_000_000) * pricing["output"]
    return round(cost, 6)
