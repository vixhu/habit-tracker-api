from fastapi import APIRouter, Depends, Query

from app.schemas.habit_completions import HabitCompletionCreate
from app.schemas.habits import HabitCreate, HabitUpdate
from app.services.habit_service import HabitService, get_habit_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/habits", tags=["Habits API"])


@router.get("/")
async def get_all_habits(
    page: int | None = Query(default=None, ge=1),
    limit: int | None = Query(default=None, ge=1, le=100),
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_all_habits(token, page=page, limit=limit)


@router.get("/{habit_id}")
async def get_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_habit_by_id(habit_id, token)


@router.post("/")
async def create_habit(
    habit_data: HabitCreate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.create_habit(habit_data, token)


@router.put("/{habit_id}")
async def update_habit(
    habit_id: int,
    habit_data: HabitUpdate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.update_habit(habit_id, habit_data, token)


@router.delete("/{habit_id}")
async def delete_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.delete_habit(habit_id, token)


@router.post("/{habit_id}/completions")
async def log_habit_action(
    habit_id: int,
    log_data: HabitCompletionCreate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.log_habit_action(habit_id, log_data, token)
