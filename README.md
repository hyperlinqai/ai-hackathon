# Cooking To-Do List

Full-stack micro-app for a live hackathon: FastAPI + PostgreSQL (asyncpg) + Pydantic v2 + PydanticAI, with a single-page HTML/JS/Tailwind frontend (no build step).

## Quick start

```bash
docker compose up -d
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000).

API docs: [http://localhost:8000/docs](http://localhost:8000/docs)

## Optional: PydanticAI

Set in `.env`:

```env
PYDANTIC_AI_MODEL=openai:gpt-4o-mini
OPENAI_API_KEY=sk-...
```

Without these, `/api/ai/parse` and `/api/ai/import` use a simple line-based fallback so demos still work offline.

## REST API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/todos` | List todos |
| POST | `/api/todos` | Create todo |
| GET | `/api/todos/{id}` | Get one |
| PATCH | `/api/todos/{id}` | Update |
| DELETE | `/api/todos/{id}` | Delete |
| PUT | `/api/todos/reorder` | Reorder `{ "items": [{ "id", "sort_order" }] }` |
| GET | `/api/ai/status` | AI configured or not |
| POST | `/api/ai/parse` | Structured steps from recipe text |
| POST | `/api/ai/import` | Parse + insert todos |

Todo fields: `title`, `notes`, `category` (`prep` \| `cook` \| `serve` \| `cleanup`), `completed`, `sort_order`.

## Meal planning

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/meal-plan/generate` | Full day plan (B/L/D, grocery, substitutions, budget scoring) |
| POST | `/api/meal-plan/generate/save` | Generate and persist |
| GET | `/api/meal-plan/latest` | Last saved plan |
| POST | `/api/meal-plan/import-prep` | Push plan into kitchen todos |
| POST | `/api/meal-plan/{id}/import-prep` | Import from saved plan |

Budget statuses: `comfortable`, `within_budget`, `tight`, `over_budget` (computed from grocery total vs `daily_budget`).

UI: **Meal plan** tab in the SPA.
