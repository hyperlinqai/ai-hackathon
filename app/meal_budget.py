from app.meal_plan_schemas import BudgetFeasibility, BudgetStatus, GroceryItem, MealPlanResult, Substitution


def meals_subtotal(result: MealPlanResult) -> float:
    m = result.meals
    return m.breakfast.estimated_cost + m.lunch.estimated_cost + m.dinner.estimated_cost


def grocery_total(items: list[GroceryItem]) -> float:
    return round(sum(i.estimated_cost for i in items), 2)


def assess_budget(
    daily_budget: float,
    meals_sub: float,
    grocery: list[GroceryItem],
    substitutions: list[Substitution],
) -> BudgetFeasibility:
    g_total = grocery_total(grocery)
    # Grocery list is authoritative for shopping; meals_sub is informational for the day card.
    estimated_day_total = g_total
    remaining = round(daily_budget - estimated_day_total, 2)

    if daily_budget <= 0:
        status = BudgetStatus.comfortable
        summary = "No budget target set."
        tips: list[str] = []
    else:
        ratio = estimated_day_total / daily_budget
        if ratio <= 0.85:
            status = BudgetStatus.comfortable
            summary = f"Under budget with about {abs(remaining):.2f} headroom."
            tips = ["Consider adding fresh herbs or a small treat."]
        elif ratio <= 1.0:
            status = BudgetStatus.within_budget
            summary = f"Fits the daily budget ({remaining:.2f} remaining)."
            tips = ["Stick to the grocery list to avoid overspend."]
        elif ratio <= 1.12:
            status = BudgetStatus.tight
            summary = f"Slightly over by {abs(remaining):.2f}; substitutions can help."
            tips = _tips_for_over(substitutions, remaining)
        else:
            status = BudgetStatus.over_budget
            summary = f"Over budget by {abs(remaining):.2f} — adjust meals or apply substitutions."
            tips = _tips_for_over(substitutions, remaining)

    return BudgetFeasibility(
        daily_budget=round(daily_budget, 2),
        meals_subtotal=round(meals_sub, 2),
        grocery_total=g_total,
        estimated_day_total=round(estimated_day_total, 2),
        remaining=remaining,
        status=status,
        summary=summary,
        tips=tips,
    )


def _tips_for_over(substitutions: list[Substitution], remaining: float) -> list[str]:
    tips: list[str] = []
    savings = sorted(substitutions, key=lambda s: s.estimated_savings, reverse=True)
    for sub in savings[:3]:
        if sub.estimated_savings > 0:
            tips.append(f"Swap {sub.original_item} → {sub.substitute} (≈ save {sub.estimated_savings:.2f}).")
    if not tips:
        tips.append("Drop one premium ingredient or swap protein for legumes.")
    if remaining < -5:
        tips.append("Consider a lighter dinner or leftovers for lunch.")
    return tips


def placeholder_budget() -> BudgetFeasibility:
    return BudgetFeasibility(
        daily_budget=0,
        meals_subtotal=0,
        grocery_total=0,
        estimated_day_total=0,
        remaining=0,
        status=BudgetStatus.comfortable,
        summary="",
    )


def apply_budget_to_plan(plan: MealPlanResult, daily_budget: float) -> MealPlanResult:
    sub = meals_subtotal(plan)
    budget = assess_budget(daily_budget, sub, plan.grocery_list, plan.substitutions)
    return plan.model_copy(update={"budget": budget})
