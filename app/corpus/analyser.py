import json

import anthropic

from app.config import settings

_SYSTEM_PROMPT = """You are a forensic linguistics expert. Analyse the provided corpus of text samples
and produce a structured JSON style profile. Your analysis must cover:

1. tone_registers — the range of tonal registers used (e.g. formal, conversational, authoritative, warm)
2. vocabulary_signatures — distinctive word choices, preferred phrases, recurring constructions
3. domain_terminology — specialised or technical terms and how they are deployed
4. cadence_patterns — sentence length distribution, rhythm, use of fragments vs compound sentences
5. warmth_authority_ratio — a float 0.0-1.0 where 0.0 is pure authority and 1.0 is pure warmth
6. distinctive_markers — any idiosyncratic patterns, verbal tics, or stylistic fingerprints

Return ONLY valid JSON with exactly these six top-level keys. No markdown, no commentary."""


def analyse_style(corpus_texts: list[str]) -> tuple[dict, float]:
    """Send batched corpus text to Anthropic for forensic style analysis.

    Args:
        corpus_texts: List of raw text samples (capped at 50).

    Returns:
        (analysis_dict, cost_usd)
    """
    capped = corpus_texts[:50]
    joined = "\n\n---\n\n".join(capped)

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.analysis_model,
        max_tokens=4096,
        system=_SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": f"Analyse the following corpus samples:\n\n{joined}"},
        ],
    )

    # Calculate cost: Sonnet pricing per 1M tokens
    input_cost = response.usage.input_tokens * 3.0 / 1_000_000
    output_cost = response.usage.output_tokens * 15.0 / 1_000_000
    cost_usd = round(input_cost + output_cost, 6)

    raw_text = response.content[0].text
    analysis = json.loads(raw_text)
    return analysis, cost_usd
