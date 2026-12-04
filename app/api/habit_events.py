from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_events import HabitMissResponse, MissReasonUpdate
from app.schemas.users import MessageResponse
from app.services.habit_event_service import (
    HabitEventService,
    get_habit_event_service,
)
from app.services.token_service import get_bearer_token

router = APIRouter(tags=["Habit Events"])


@router.post(
    "/habits/{habit_id}/events/skip", response_model=MessageResponse, status_code=201
)
async def skip_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.skip_habit(habit_id, token)


@router.delete("/habits/{habit_id}/events/skip", response_model=MessageResponse)
async def undo_skip(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.undo_skip(habit_id, token)


@router.delete("/habits/{habit_id}/events/miss", response_model=MessageResponse)
async def undo_miss(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.undo_miss(habit_id, token)


@router.post(
    "/habits/{habit_id}/events/miss", response_model=MessageResponse, status_code=201
)
async def miss_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.record_missed_habit(habit_id, token)


@router.patch(
    "/habits/{habit_id}/events/misses/{miss_id}", response_model=MessageResponse
)
async def update_missed_reason(
    habit_id: int,
    miss_id: int,
    body: MissReasonUpdate,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.update_missed_reason(
        habit_id, miss_id, body.reason, token
    )


@router.get("/habit-events/misses", response_model=list[HabitMissResponse])
async def list_missed_habits(
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.list_missed_habits(token)


@router.get(
    "/habit-events/misses/date/{missed_on}", response_model=list[HabitMissResponse]
)
async def list_misses_by_date(
    missed_on: date,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.list_misses_by_date(missed_on, token)


@router.get("/habits/{habit_id}/events/misses", response_model=list[HabitMissResponse])
async def list_habit_misses(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_event_service: HabitEventService = Depends(get_habit_event_service),
):
    return await habit_event_service.list_habit_misses(habit_id, token)
