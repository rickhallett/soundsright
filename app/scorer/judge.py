import json

import anthropic

from app.config import settings
from app.cost import record_cost


def judge_artifact(
    generated_text: str, dimensions: list[dict]
) -> tuple[list[dict], float]:
    """Score generated text on each rubric dimension using LLM-as-judge.

    Args:
        generated_text: The text to evaluate.
        dimensions: List of dicts with "id", "name", "label", "description".

    Returns:
        (list of {"dimension_id": str, "score": int}, cost_usd)
    """
    # Build the dimension descriptions for the prompt
    dim_lines = []
    for d in dimensions:
        dim_lines.append(f'- {d["name"]} ({d["label"]}): {d["description"]}')
    dim_block = "\n".join(dim_lines)

    system_prompt = (
        "You are a writing quality judge. You will be given a piece of "
        "generated content and a set of scoring dimensions. Score each "
        "dimension from 1 (worst) to 10 (best).\n\n"
        "Respond with ONLY a JSON object mapping dimension name to integer "
        'score. Example: {"tonal_warmth": 7, "vocabulary_match": 8}\n\n'
        "## Dimensions\n"
        f"{dim_block}"
    )

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    response = client.messages.create(
        model=settings.judge_model,
        max_tokens=1024,
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": (
                    "Score the following content on each dimension:\n\n"
                    f"{generated_text}"
                ),
            }
        ],
    )

    raw_text = response.content[0].text.strip()

    # Parse JSON from response (handle markdown code fences)
    if raw_text.startswith("```"):
        # Strip code fences
        lines = raw_text.split("\n")
        lines = [l for l in lines if not l.startswith("```")]
        raw_text = "\n".join(lines)

    raw_scores = json.loads(raw_text)

    # Build name -> id lookup
    name_to_id = {d["name"]: d["id"] for d in dimensions}

    scores = []
    for d in dimensions:
        raw_score = raw_scores.get(d["name"])
        if raw_score is None:
            raw_score = 5  # default if LLM missed a dimension
        score = max(1, min(10, int(raw_score)))
        scores.append({"dimension_id": name_to_id[d["name"]], "score": score})

    # record_cost signature requires db but only does arithmetic
    cost_usd = record_cost(
        None,  # type: ignore[arg-type]
        settings.judge_model,
        response.usage.input_tokens,
        response.usage.output_tokens,
    )

    return scores, cost_usd
