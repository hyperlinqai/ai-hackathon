from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


class BudgetStatus(str, Enum):
    comfortable = "comfortable"
    within_budget = "within_budget"
    tight = "tight"
    over_budget = "over_budget"


class MealPlanRequest(BaseModel):
    plan_for_date: date | None = None
    household_size: int = Field(default=2, ge=1, le=12)
    daily_budget: float = Field(default=25.0, gt=0, description="Target spend for this day")
    currency: str = Field(default="USD", max_length=8)
    dietary_notes: str = Field(default="", max_length=2000)
    preferences: str = Field(default="", max_length=2000)
    pantry_staples: str = Field(default="", max_length=2000)
    save: bool = False


class PlannedMeal(BaseModel):
    name: str = Field(max_length=200)
    summary: str = Field(default="", max_length=500)
    prep_minutes: int = Field(default=20, ge=0, le=480)
    estimated_cost: float = Field(default=0, ge=0)


class DayMealPlan(BaseModel):
    breakfast: PlannedMeal
    lunch: PlannedMeal
    dinner: PlannedMeal


class GroceryItem(BaseModel):
    item: str
    quantity: str = ""
    aisle: str = Field(default="General", description="Store section")
    estimated_cost: float = Field(ge=0)
    used_in: list[str] = Field(default_factory=list, description="Meal names using this item")


class Substitution(BaseModel):
    original_item: str
    substitute: str
    reason: str = ""
    estimated_savings: float = Field(default=0, ge=0)
    applies_to_meal: str | None = None


class BudgetFeasibility(BaseModel):
    daily_budget: float
    meals_subtotal: float
    grocery_total: float
    estimated_day_total: float
    remaining: float
    status: BudgetStatus
    summary: str
    tips: list[str] = Field(default_factory=list)


class MealPlanBody(BaseModel):
    """Structured plan from AI before budget scoring."""

    plan_for_date: date
    title: str
    meals: DayMealPlan
    grocery_list: list[GroceryItem]
    substitutions: list[Substitution] = Field(default_factory=list)
    source: Literal["ai", "template"] = "ai"


class MealPlanResult(MealPlanBody):
    budget: BudgetFeasibility


class MealPlanRecord(BaseModel):
    id: int
    plan_for_date: date
    request: MealPlanRequest
    result: MealPlanResult
    created_at: datetime


class MealPlanImportPrepRequest(BaseModel):
    include_cleanup: bool = True


class MealPlanImportBody(BaseModel):
    plan: MealPlanResult
    include_cleanup: bool = True
