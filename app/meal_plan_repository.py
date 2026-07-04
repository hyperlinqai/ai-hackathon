import asyncpg

from app.meal_plan_schemas import MealPlanRecord, MealPlanRequest, MealPlanResult


def _loads_request(raw: str | dict) -> MealPlanRequest:
    if isinstance(raw, str):
        return MealPlanRequest.model_validate_json(raw)
    return MealPlanRequest.model_validate(raw)


def _loads_result(raw: str | dict) -> MealPlanResult:
    if isinstance(raw, str):
        return MealPlanResult.model_validate_json(raw)
    return MealPlanResult.model_validate(raw)


async def save_meal_plan(pool: asyncpg.Pool, req: MealPlanRequest, result: MealPlanResult) -> MealPlanRecord:
    row = await pool.fetchrow(
        """
        INSERT INTO meal_plans (plan_for_date, request_json, result_json)
        VALUES ($1, $2::jsonb, $3::jsonb)
        RETURNING id, plan_for_date, request_json, result_json, created_at
        """,
        result.plan_for_date,
        req.model_dump_json(),
        result.model_dump_json(),
    )
    assert row is not None
    return MealPlanRecord(
        id=row["id"],
        plan_for_date=row["plan_for_date"],
        request=_loads_request(row["request_json"]),
        result=_loads_result(row["result_json"]),
        created_at=row["created_at"],
    )


async def get_latest_meal_plan(pool: asyncpg.Pool) -> MealPlanRecord | None:
    row = await pool.fetchrow(
        """
        SELECT id, plan_for_date, request_json, result_json, created_at
        FROM meal_plans
        ORDER BY created_at DESC
        LIMIT 1
        """
    )
    if row is None:
        return None
    return MealPlanRecord(
        id=row["id"],
        plan_for_date=row["plan_for_date"],
        request=_loads_request(row["request_json"]),
        result=_loads_result(row["result_json"]),
        created_at=row["created_at"],
    )


async def get_meal_plan(pool: asyncpg.Pool, plan_id: int) -> MealPlanRecord | None:
    row = await pool.fetchrow(
        """
        SELECT id, plan_for_date, request_json, result_json, created_at
        FROM meal_plans WHERE id = $1
        """,
        plan_id,
    )
    if row is None:
        return None
    return MealPlanRecord(
        id=row["id"],
        plan_for_date=row["plan_for_date"],
        request=_loads_request(row["request_json"]),
        result=_loads_result(row["result_json"]),
        created_at=row["created_at"],
    )
