import os
from datetime import date

from pydantic_ai import Agent

from app.config import settings
from app.meal_budget import apply_budget_to_plan, placeholder_budget
from app.meal_plan_schemas import MealPlanBody, MealPlanRequest, MealPlanResult

_meal_agent: Agent[None, MealPlanBody] | None = None


def get_meal_agent() -> Agent[None, MealPlanBody]:
    global _meal_agent
    if _meal_agent is None:
        if not settings.pydantic_ai_model or not settings.pydantic_ai_model.strip():
            raise RuntimeError("AI is not configured")
        if settings.openai_api_key:
            os.environ.setdefault("OPENAI_API_KEY", settings.openai_api_key)
        _meal_agent = Agent(
            settings.pydantic_ai_model.strip(),
            output_type=MealPlanBody,
            instructions=(
                "You are a practical meal planner for home cooks. Produce one day with "
                "breakfast, lunch, and dinner. Include a consolidated grocery list with "
                "realistic quantities and USD estimated_cost per line. Suggest 2–5 ingredient "
                "substitutions that save money or match dietary notes. "
                "Keep meals achievable in under 45 min prep unless preferences say otherwise. "
                "Align costs: grocery_list estimated_cost should sum close to realistic day spend."
            ),
        )
    return _meal_agent


def _body_to_result(body: MealPlanBody, daily_budget: float) -> MealPlanResult:
    draft = MealPlanResult(**body.model_dump(), budget=placeholder_budget())
    return apply_budget_to_plan(draft, daily_budget)


async def generate_with_ai(req: MealPlanRequest) -> MealPlanResult:
    plan_date = req.plan_for_date or date.today()
    agent = get_meal_agent()
    prompt = (
        f"Plan date: {plan_date.isoformat()}\n"
        f"Household size: {req.household_size}\n"
        f"Daily budget (USD): {req.daily_budget}\n"
        f"Dietary notes: {req.dietary_notes or 'none'}\n"
        f"Preferences: {req.preferences or 'balanced, home-style'}\n"
        f"Pantry already have: {req.pantry_staples or 'basic staples'}\n\n"
        "Return title, meals (breakfast/lunch/dinner each with name, summary, prep_minutes, "
        "estimated_cost), grocery_list, substitutions, and plan_for_date."
    )
    result = await agent.run(prompt)
    body = result.output.model_copy(update={"plan_for_date": plan_date, "source": "ai"})
    return _body_to_result(body, req.daily_budget)
