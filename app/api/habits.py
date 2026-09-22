from fastapi import APIRouter, Depends, Header, Query

from app.schemas.habit_completions import HabitCompletionCreate, HabitCompletionOut
from app.schemas.habits import HabitCreate, HabitUpdate
from app.schemas.reporting import TodayResponse
from app.services.habit_service import HabitService, get_habit_service
from app.services.schedule import resolve_day
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/habits", tags=["Habits API"])


@router.get("/")
async def get_all_habits(
    page: int | None = Query(default=None, ge=1),
    limit: int | None = Query(default=None, ge=1, le=100),
    include_archived: bool = Query(default=False),
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_all_habits(
        token,
        page=page,
        limit=limit,
        include_archived=include_archived,
    )


@router.get("/today", response_model=TodayResponse)
async def get_today(
    date: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
    x_timezone: str | None = Header(default=None),
):
    return await habit_service.get_today(token, resolve_day(date, x_timezone))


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


@router.get("/{habit_id}/completions", response_model=list[HabitCompletionOut])
async def list_completions(
    habit_id: int,
    from_date: str | None = Query(default=None, alias="from", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    to_date: str | None = Query(default=None, alias="to", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_completions(habit_id, token, from_date, to_date)


@router.post("/{habit_id}/completions")
async def log_habit_action(
    habit_id: int,
    log_data: HabitCompletionCreate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.log_habit_action(habit_id, log_data, token)


@router.delete("/{habit_id}/completions/{completion_id}")
async def delete_completion(
    habit_id: int,
    completion_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.delete_completion(habit_id, completion_id, token)
