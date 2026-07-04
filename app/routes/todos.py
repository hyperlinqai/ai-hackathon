from fastapi import APIRouter, HTTPException

from app import ai as ai_service
from app.config import settings
from app.db import get_pool
from app.repository import bulk_create, create_todo, delete_todo, get_todo, list_todos, reorder_todos, update_todo
from app.schemas import (
    AiImportRequest,
    AiParseRequest,
    AiParseResponse,
    AiStatusResponse,
    TodoCreate,
    TodoRead,
    TodoReorderRequest,
    TodoUpdate,
)

router = APIRouter(prefix="/api/todos", tags=["todos"])


@router.get("", response_model=list[TodoRead])
async def api_list_todos() -> list[TodoRead]:
    pool = await get_pool()
    return await list_todos(pool)


@router.post("", response_model=TodoRead, status_code=201)
async def api_create_todo(body: TodoCreate) -> TodoRead:
    pool = await get_pool()
    return await create_todo(pool, body)


@router.put("/reorder", status_code=204)
async def api_reorder_todos(body: TodoReorderRequest) -> None:
    pool = await get_pool()
    await reorder_todos(pool, [(i.id, i.sort_order) for i in body.items])


@router.get("/{todo_id}", response_model=TodoRead)
async def api_get_todo(todo_id: int) -> TodoRead:
    pool = await get_pool()
    todo = await get_todo(pool, todo_id)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@router.patch("/{todo_id}", response_model=TodoRead)
async def api_update_todo(todo_id: int, body: TodoUpdate) -> TodoRead:
    pool = await get_pool()
    todo = await update_todo(pool, todo_id, body)
    if todo is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todo


@router.delete("/{todo_id}", status_code=204)
async def api_delete_todo(todo_id: int) -> None:
    pool = await get_pool()
    if not await delete_todo(pool, todo_id):
        raise HTTPException(status_code=404, detail="Todo not found")


ai_router = APIRouter(prefix="/api/ai", tags=["ai"])


@ai_router.get("/status", response_model=AiStatusResponse)
async def api_ai_status() -> AiStatusResponse:
    enabled = ai_service.ai_enabled()
    return AiStatusResponse(
        enabled=enabled,
        model=settings.pydantic_ai_model.strip() if enabled else None,
    )


@ai_router.post("/parse", response_model=AiParseResponse)
async def api_ai_parse(body: AiParseRequest) -> AiParseResponse:
    if ai_service.ai_enabled():
        try:
            return await ai_service.parse_cooking_text(body.text, body.dish_name)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AI request failed: {exc}") from exc
    return ai_service.mock_parse(body.text, body.dish_name)


@ai_router.post("/import", response_model=list[TodoRead])
async def api_ai_import(body: AiImportRequest) -> list[TodoRead]:
    if ai_service.ai_enabled():
        try:
            parsed = await ai_service.parse_cooking_text(body.text, body.dish_name)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"AI request failed: {exc}") from exc
    else:
        parsed = ai_service.mock_parse(body.text, body.dish_name)

    pool = await get_pool()
    if body.replace_incomplete:
        await pool.execute("DELETE FROM cooking_todos WHERE completed = FALSE")

    max_order = await pool.fetchval(
        "SELECT COALESCE(MAX(sort_order), -1) FROM cooking_todos WHERE completed = FALSE"
    )
    steps = [(s.title, s.notes, s.category) for s in parsed.steps]
    return await bulk_create(pool, steps, int(max_order) + 1)
