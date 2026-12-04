from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_tracking import MissedHabitResponse, MissedReasonUpdate
from app.schemas.users import MessageResponse
from app.services.habit_tracking_service import (
    HabitTrackingService,
    get_habit_tracking_service,
)
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/habit-events", tags=["Habit Events"])


@router.post("/habits/{habit_id}/skip", response_model=MessageResponse, status_code=201)
async def skip_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.skip_habit(habit_id, token)


@router.delete("/habits/{habit_id}/skip", response_model=MessageResponse)
async def undo_skip(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.undo_skip(habit_id, token)


@router.delete("/habits/{habit_id}/miss", response_model=MessageResponse)
async def undo_miss(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.undo_miss(habit_id, token)


@router.post("/habits/{habit_id}/miss", response_model=MessageResponse, status_code=201)
async def miss_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.record_missed_habit(habit_id, token)


@router.patch("/habits/{habit_id}/misses/{missed_id}", response_model=MessageResponse)
async def update_missed_reason(
    habit_id: int,
    missed_id: int,
    body: MissedReasonUpdate,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.update_missed_reason(
        habit_id, missed_id, body.reason, token
    )


@router.get("/misses", response_model=list[MissedHabitResponse])
async def get_missed_habits(
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.get_missed_habits(token)


@router.get("/misses/date/{missed_on}", response_model=list[MissedHabitResponse])
async def get_missed_habits_by_date(
    missed_on: date,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.get_miss_by_date(missed_on, token)


@router.get("/habits/{habit_id}/misses", response_model=list[MissedHabitResponse])
async def get_missed_habits_by_habit_id(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return await habit_tracking_service.get_miss_by_habit_id(habit_id, token)
