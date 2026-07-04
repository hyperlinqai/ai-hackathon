from datetime import date

from app.meal_budget import apply_budget_to_plan, placeholder_budget
from app.meal_plan_schemas import (
    DayMealPlan,
    GroceryItem,
    MealPlanRequest,
    MealPlanResult,
    PlannedMeal,
    Substitution,
)


def _scale_cost(base: float, household_size: int) -> float:
    if household_size <= 2:
        return base
    return round(base * (0.75 + 0.25 * household_size), 2)


def generate_template(req: MealPlanRequest) -> MealPlanResult:
    plan_date = req.plan_for_date or date.today()
    h = req.household_size
    pref = (req.preferences + " " + req.dietary_notes).lower()
    veg = any(k in pref for k in ("vegetarian", "vegan", "plant"))

    if veg:
        b = PlannedMeal(
            name="Vegetable omelette & fruit",
            summary="Eggs or tofu scramble with peppers, spinach, side of seasonal fruit.",
            prep_minutes=15,
            estimated_cost=_scale_cost(4.5, h),
        )
        l = PlannedMeal(
            name="Chickpea salad bowls",
            summary="Chickpeas, cucumber, tomato, lemon tahini dressing, pita.",
            prep_minutes=20,
            estimated_cost=_scale_cost(6.0, h),
        )
        d = PlannedMeal(
            name="Lentil coconut curry",
            summary="Red lentils, coconut milk, spinach, rice.",
            prep_minutes=35,
            estimated_cost=_scale_cost(7.5, h),
        )
        grocery = [
            GroceryItem(item="Eggs or firm tofu", quantity="6 eggs or 1 block", aisle="Protein", estimated_cost=_scale_cost(3.5, h), used_in=["Breakfast"]),
            GroceryItem(item="Spinach", quantity="1 bag", aisle="Produce", estimated_cost=2.5, used_in=["Breakfast", "Dinner"]),
            GroceryItem(item="Chickpeas", quantity="2 cans", aisle="Pantry", estimated_cost=2.2, used_in=["Lunch"]),
            GroceryItem(item="Red lentils", quantity="1 lb", aisle="Pantry", estimated_cost=2.0, used_in=["Dinner"]),
            GroceryItem(item="Coconut milk", quantity="1 can", aisle="Pantry", estimated_cost=1.8, used_in=["Dinner"]),
            GroceryItem(item="Mixed fruit", quantity="2–3 pieces", aisle="Produce", estimated_cost=3.0, used_in=["Breakfast"]),
            GroceryItem(item="Rice", quantity="1 lb", aisle="Pantry", estimated_cost=1.5, used_in=["Dinner"]),
        ]
        subs = [
            Substitution(original_item="Coconut milk", substitute="Greek yogurt + water", reason="Cheaper tang", estimated_savings=0.8, applies_to_meal="Dinner"),
            Substitution(original_item="Fresh fruit", substitute="Frozen berries", reason="Lower cost, less waste", estimated_savings=1.2, applies_to_meal="Breakfast"),
        ]
    else:
        b = PlannedMeal(
            name="Yogurt parfait & toast",
            summary="Greek yogurt, granola, honey, whole-grain toast.",
            prep_minutes=10,
            estimated_cost=_scale_cost(4.0, h),
        )
        l = PlannedMeal(
            name="Chicken rice bowl",
            summary="Grilled chicken thigh, jasmine rice, steamed broccoli, soy-ginger glaze.",
            prep_minutes=25,
            estimated_cost=_scale_cost(7.0, h),
        )
        d = PlannedMeal(
            name="Pan-seared salmon & greens",
            summary="Salmon fillets, garlic green beans, lemon potatoes.",
            prep_minutes=30,
            estimated_cost=_scale_cost(9.5, h),
        )
        grocery = [
            GroceryItem(item="Greek yogurt", quantity="32 oz", aisle="Dairy", estimated_cost=4.5, used_in=["Breakfast"]),
            GroceryItem(item="Granola", quantity="1 small box", aisle="Pantry", estimated_cost=3.5, used_in=["Breakfast"]),
            GroceryItem(item="Chicken thighs", quantity=f"{h * 2} pieces", aisle="Protein", estimated_cost=_scale_cost(5.0, h), used_in=["Lunch"]),
            GroceryItem(item="Jasmine rice", quantity="2 cups dry", aisle="Pantry", estimated_cost=1.2, used_in=["Lunch"]),
            GroceryItem(item="Broccoli", quantity="1 head", aisle="Produce", estimated_cost=2.0, used_in=["Lunch"]),
            GroceryItem(item="Salmon fillets", quantity=f"{h} fillets", aisle="Seafood", estimated_cost=_scale_cost(8.0, h), used_in=["Dinner"]),
            GroceryItem(item="Green beans", quantity="1 lb", aisle="Produce", estimated_cost=2.5, used_in=["Dinner"]),
            GroceryItem(item="Baby potatoes", quantity="1.5 lb", aisle="Produce", estimated_cost=2.8, used_in=["Dinner"]),
        ]
        subs = [
            Substitution(original_item="Salmon", substitute="Canned tuna or mackerel", reason="Budget protein", estimated_savings=4.0, applies_to_meal="Dinner"),
            Substitution(original_item="Chicken thighs", substitute="Ground turkey", reason="Often cheaper per serving", estimated_savings=1.5, applies_to_meal="Lunch"),
            Substitution(original_item="Fresh broccoli", substitute="Frozen broccoli florets", reason="Less waste, lower price", estimated_savings=0.8, applies_to_meal="Lunch"),
        ]

    title = f"{plan_date.strftime('%A')} meal plan"
    if req.preferences.strip():
        title = f"{title} — {req.preferences.strip()[:40]}"

    draft = MealPlanResult(
        plan_for_date=plan_date,
        title=title,
        meals=DayMealPlan(breakfast=b, lunch=l, dinner=d),
        grocery_list=grocery,
        substitutions=subs,
        budget=placeholder_budget(),
        source="template",
    )
    return apply_budget_to_plan(draft, req.daily_budget)
