import asyncpg

from app.schemas import TodoCategory, TodoCreate, TodoRead, TodoUpdate


def _row_to_read(row: asyncpg.Record) -> TodoRead:
    return TodoRead(
        id=row["id"],
        title=row["title"],
        notes=row["notes"],
        category=TodoCategory(row["category"]),
        completed=row["completed"],
        sort_order=row["sort_order"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


async def list_todos(pool: asyncpg.Pool) -> list[TodoRead]:
    rows = await pool.fetch(
        """
        SELECT id, title, notes, category, completed, sort_order, created_at, updated_at
        FROM cooking_todos
        ORDER BY completed ASC, sort_order ASC, id ASC
        """
    )
    return [_row_to_read(r) for r in rows]


async def create_todo(pool: asyncpg.Pool, data: TodoCreate) -> TodoRead:
    max_order = await pool.fetchval(
        "SELECT COALESCE(MAX(sort_order), -1) FROM cooking_todos WHERE completed = FALSE"
    )
    row = await pool.fetchrow(
        """
        INSERT INTO cooking_todos (title, notes, category, sort_order)
        VALUES ($1, $2, $3, $4)
        RETURNING id, title, notes, category, completed, sort_order, created_at, updated_at
        """,
        data.title.strip(),
        data.notes.strip(),
        data.category.value,
        int(max_order) + 1,
    )
    assert row is not None
    return _row_to_read(row)


async def get_todo(pool: asyncpg.Pool, todo_id: int) -> TodoRead | None:
    row = await pool.fetchrow(
        """
        SELECT id, title, notes, category, completed, sort_order, created_at, updated_at
        FROM cooking_todos WHERE id = $1
        """,
        todo_id,
    )
    return _row_to_read(row) if row else None


async def update_todo(pool: asyncpg.Pool, todo_id: int, data: TodoUpdate) -> TodoRead | None:
    existing = await get_todo(pool, todo_id)
    if existing is None:
        return None

    title = data.title.strip() if data.title is not None else existing.title
    notes = data.notes.strip() if data.notes is not None else existing.notes
    category = data.category.value if data.category is not None else existing.category.value
    completed = data.completed if data.completed is not None else existing.completed
    sort_order = data.sort_order if data.sort_order is not None else existing.sort_order

    row = await pool.fetchrow(
        """
        UPDATE cooking_todos
        SET title = $2, notes = $3, category = $4, completed = $5, sort_order = $6,
            updated_at = NOW()
        WHERE id = $1
        RETURNING id, title, notes, category, completed, sort_order, created_at, updated_at
        """,
        todo_id,
        title,
        notes,
        category,
        completed,
        sort_order,
    )
    assert row is not None
    return _row_to_read(row)


async def delete_todo(pool: asyncpg.Pool, todo_id: int) -> bool:
    result = await pool.execute("DELETE FROM cooking_todos WHERE id = $1", todo_id)
    return result == "DELETE 1"


async def reorder_todos(pool: asyncpg.Pool, items: list[tuple[int, int]]) -> None:
    async with pool.acquire() as conn:
        async with conn.transaction():
            for todo_id, sort_order in items:
                await conn.execute(
                    """
                    UPDATE cooking_todos SET sort_order = $2, updated_at = NOW() WHERE id = $1
                    """,
                    todo_id,
                    sort_order,
                )


async def bulk_create(
    pool: asyncpg.Pool, steps: list[tuple[str, str, str]], start_order: int
) -> list[TodoRead]:
    created: list[TodoRead] = []
    order = start_order
    async with pool.acquire() as conn:
        async with conn.transaction():
            for title, notes, category in steps:
                row = await conn.fetchrow(
                    """
                    INSERT INTO cooking_todos (title, notes, category, sort_order)
                    VALUES ($1, $2, $3, $4)
                    RETURNING id, title, notes, category, completed, sort_order, created_at, updated_at
                    """,
                    title,
                    notes,
                    category,
                    order,
                )
                assert row is not None
                created.append(_row_to_read(row))
                order += 1
    return created
