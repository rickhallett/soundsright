import json

import anthropic

from app.config import settings

_SYSTEM_PROMPT = """You are an expert in content evaluation rubric design. Given a style analysis profile,
derive 4-7 scoring dimensions that capture the essential qualities of this writing style.

Each dimension must be a JSON object with these fields:
- name: snake_case identifier (e.g. "tonal_warmth", "vocabulary_precision")
- label: human-readable title (e.g. "Tonal Warmth", "Vocabulary Precision")
- description: 2-3 sentences explaining what this dimension measures, with examples of what a high score (9-10) and low score (1-3) would look like
- weight: float, default 1.0 — increase for dimensions that are more central to the style identity

Return ONLY a valid JSON array of dimension objects. No markdown, no commentary."""


def derive_dimensions(style_analysis: dict) -> tuple[list[dict], float]:
    """Send a style analysis to Anthropic and derive rubric dimensions.

    Args:
        style_analysis: The style analysis dict from a StyleAnalysis record.

    Returns:
        (list of dimension dicts, cost_usd)
    """
    analysis_text = json.dumps(style_analysis, indent=2)

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.analysis_model,
        max_tokens=4096,
        system=_SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Derive scoring dimensions from this style analysis:\n\n{analysis_text}",
            },
        ],
    )

    # Calculate cost: Sonnet pricing per 1M tokens
    input_cost = response.usage.input_tokens * 3.0 / 1_000_000
    output_cost = response.usage.output_tokens * 15.0 / 1_000_000
    cost_usd = round(input_cost + output_cost, 6)

    raw_text = response.content[0].text
    dimensions = json.loads(raw_text)
    return dimensions, cost_usd
