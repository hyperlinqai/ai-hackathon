from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db import close_db, init_db
from app.routes.meal_plan import router as meal_plan_router
from app.routes.todos import ai_router, router as todos_router

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(
    title="Cooking To-Do List",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(todos_router)
app.include_router(ai_router)
app.include_router(meal_plan_router)

if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def spa_index():
    index = STATIC_DIR / "index.html"
    if not index.is_file():
        return {"message": "Cooking To-Do API — add static/index.html"}
    return FileResponse(index)


@app.get("/health")
async def health():
    return {"status": "ok"}
