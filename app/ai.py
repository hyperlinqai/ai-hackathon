import os

from pydantic_ai import Agent

from app.config import settings
from app.schemas import AiParseResponse, AiSuggestedStep

_parse_agent: Agent[None, AiParseResponse] | None = None


def ai_enabled() -> bool:
    return bool(settings.pydantic_ai_model and settings.pydantic_ai_model.strip())


def get_parse_agent() -> Agent[None, AiParseResponse]:
    global _parse_agent
    if _parse_agent is None:
        if not ai_enabled():
            raise RuntimeError("AI is not configured")
        if settings.openai_api_key:
            os.environ.setdefault("OPENAI_API_KEY", settings.openai_api_key)
        _parse_agent = Agent(
            settings.pydantic_ai_model.strip(),
            output_type=AiParseResponse,
            instructions=(
                "You are a sous-chef assistant. Turn recipe text, ingredient lists, or "
                "vague cooking plans into a clear, ordered checklist for a home cook. "
                "Each step must be one concrete action. Use categories: prep (chop, marinate), "
                "cook (heat, simmer, bake), serve (plate, garnish), cleanup (dishes, wipe). "
                "Keep titles under 80 characters. Put timing tips in notes."
            ),
        )
    return _parse_agent


async def parse_cooking_text(text: str, dish_name: str | None) -> AiParseResponse:
    agent = get_parse_agent()
    hint = f'Dish name hint: "{dish_name}".\n\n' if dish_name else ""
    prompt = (
        f"{hint}Extract cooking to-do steps from this text:\n\n{text.strip()}\n\n"
        "Return a sensible dish_name and 4–20 ordered steps."
    )
    result = await agent.run(prompt)
    return result.output


def mock_parse(text: str, dish_name: str | None) -> AiParseResponse:
    """Offline fallback when no LLM is configured (hackathon demo)."""
    lines = [ln.strip() for ln in text.replace("\r", "").split("\n") if ln.strip()]
    steps: list[AiSuggestedStep] = []
    for ln in lines[:20]:
        lower = ln.lower()
        if any(w in lower for w in ("serve", "plate", "garnish")):
            cat = "serve"
        elif any(w in lower for w in ("wash", "clean", "wipe", "dish")):
            cat = "cleanup"
        elif any(w in lower for w in ("bake", "fry", "simmer", "boil", "roast", "cook")):
            cat = "cook"
        else:
            cat = "prep"
        steps.append(AiSuggestedStep(title=ln[:500], notes="", category=cat))
    if not steps:
        steps = [
            AiSuggestedStep(title="Review recipe and gather ingredients", category="prep"),
            AiSuggestedStep(title="Prep ingredients", category="prep"),
            AiSuggestedStep(title="Cook main dish", category="cook"),
            AiSuggestedStep(title="Serve and taste", category="serve"),
        ]
    name = dish_name or "Today's dish"
    if not dish_name and lines:
        name = lines[0][:120]
    return AiParseResponse(dish_name=name, steps=steps)
