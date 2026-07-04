from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class TodoCategory(str, Enum):
    prep = "prep"
    cook = "cook"
    serve = "serve"
    cleanup = "cleanup"


class TodoCreate(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=2000)
    category: TodoCategory = TodoCategory.prep


class TodoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)
    category: TodoCategory | None = None
    completed: bool | None = None
    sort_order: int | None = None


class TodoRead(BaseModel):
    id: int
    title: str
    notes: str
    category: TodoCategory
    completed: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime


class TodoReorderItem(BaseModel):
    id: int
    sort_order: int


class TodoReorderRequest(BaseModel):
    items: list[TodoReorderItem] = Field(min_length=1)


class AiParseRequest(BaseModel):
    text: str = Field(min_length=3, max_length=8000)
    dish_name: str | None = Field(default=None, max_length=200)


class AiSuggestedStep(BaseModel):
    title: str = Field(description="Short actionable step for the cook")
    notes: str = Field(default="", description="Optional timing or detail")
    category: Literal["prep", "cook", "serve", "cleanup"] = Field(
        default="prep",
        description="Which phase of cooking this step belongs to",
    )


class AiParseResponse(BaseModel):
    dish_name: str
    steps: list[AiSuggestedStep]


class AiImportRequest(AiParseRequest):
    replace_incomplete: bool = False


class AiStatusResponse(BaseModel):
    enabled: bool
    model: str | None = None
