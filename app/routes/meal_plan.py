from fastapi import APIRouter, HTTPException

from app import ai as ai_service
from app.db import get_pool
from app.meal_plan_ai import generate_with_ai
from app.meal_plan_repository import get_latest_meal_plan, get_meal_plan, save_meal_plan
from app.meal_plan_schemas import (
    MealPlanImportBody,
    MealPlanImportPrepRequest,
    MealPlanRecord,
    MealPlanRequest,
    MealPlanResult,
)
from app.meal_plan_template import generate_template
from app.repository import bulk_create
from app.schemas import TodoCategory

router = APIRouter(prefix="/api/meal-plan", tags=["meal-plan"])


async def _generate(req: MealPlanRequest) -> MealPlanResult:
    if ai_service.ai_enabled():
        try:
            return await generate_with_ai(req)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Meal plan AI failed: {exc}") from exc
    return generate_template(req)


async def _import_prep_steps(pool, plan: MealPlanResult, include_cleanup: bool) -> dict:
    steps: list[tuple[str, str, str]] = []
    for label, meal in (
        ("Breakfast", plan.meals.breakfast),
        ("Lunch", plan.meals.lunch),
        ("Dinner", plan.meals.dinner),
    ):
        steps.append((f"Prep {label.lower()}: {meal.name}", meal.summary[:500], TodoCategory.prep.value))
        steps.append((f"Cook {label.lower()}: {meal.name}", f"~{meal.prep_minutes} min", TodoCategory.cook.value))
        steps.append((f"Serve {label.lower()}", meal.name, TodoCategory.serve.value))
    for item in plan.grocery_list:
        steps.append((f"Buy {item.item}", item.quantity, TodoCategory.prep.value))
    if include_cleanup:
        steps.append(("Kitchen cleanup", "Dishes and wipe counters", TodoCategory.cleanup.value))

    max_order = await pool.fetchval(
        "SELECT COALESCE(MAX(sort_order), -1) FROM cooking_todos WHERE completed = FALSE"
    )
    created = await bulk_create(pool, steps, int(max_order) + 1)
    return {"imported": len(created)}


@router.post("/generate", response_model=MealPlanResult)
async def api_generate_meal_plan(body: MealPlanRequest) -> MealPlanResult:
    result = await _generate(body)
    if body.save:
        pool = await get_pool()
        await save_meal_plan(pool, body, result)
    return result


@router.post("/generate/save", response_model=MealPlanRecord)
async def api_generate_and_save(body: MealPlanRequest) -> MealPlanRecord:
    req = body.model_copy(update={"save": True})
    result = await _generate(req)
    pool = await get_pool()
    return await save_meal_plan(pool, req, result)


@router.get("/latest", response_model=MealPlanRecord)
async def api_latest_meal_plan() -> MealPlanRecord:
    pool = await get_pool()
    record = await get_latest_meal_plan(pool)
    if record is None:
        raise HTTPException(status_code=404, detail="No saved meal plan yet")
    return record


@router.post("/import-prep", response_model=dict)
async def api_import_prep_inline(body: MealPlanImportBody) -> dict:
    pool = await get_pool()
    return await _import_prep_steps(pool, body.plan, body.include_cleanup)


@router.get("/{plan_id}", response_model=MealPlanRecord)
async def api_get_meal_plan(plan_id: int) -> MealPlanRecord:
    pool = await get_pool()
    record = await get_meal_plan(pool, plan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Meal plan not found")
    return record


@router.post("/{plan_id}/import-prep", response_model=dict)
async def api_import_prep_saved(plan_id: int, body: MealPlanImportPrepRequest) -> dict:
    pool = await get_pool()
    record = await get_meal_plan(pool, plan_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Meal plan not found")
    return await _import_prep_steps(pool, record.result, body.include_cleanup)
