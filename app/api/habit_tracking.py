from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_tracking import MissedReasonUpdate
from app.schemas.users import MessageResponse
from app.services.habit_tracking_service import (
    HabitTrackingService,
    get_habit_tracking_service,
)
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/habit-tracking", tags=["Habit Tracking API"])


@router.post("/skip-habit/{habit_id}")
def skip_habit(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.skip_habit(habit_id, token)


@router.post("/undo-skip/{habit_id}")
def undo_skip(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.undo_skip(habit_id, token)


@router.post("/undo-miss/{habit_id}", response_model=MessageResponse)
def undo_miss(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.undo_miss(habit_id, token)


@router.post("/miss-habit/{habit_id}")
def miss_habit(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.record_missed_habit(habit_id, token)


@router.put("/miss-habit/{habit_id}/{missed_id}")
def update_missed_reason(
    habit_id: int,
    missed_id: int,
    body: MissedReasonUpdate,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.update_missed_reason(
        habit_id, missed_id, body.reason, token
    )


@router.get("/missed-habits")
def get_missed_habits(
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.get_missed_habits(token)


@router.get("/missed-habits/by-date/{missed_on}")
def get_missed_habits_by_date(
    missed_on: date,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.get_miss_by_date(missed_on, token)


@router.get("/missed-habits/by-habit/{habit_id}")
def get_missed_habits_by_habit_id(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_tracking_service: HabitTrackingService = Depends(get_habit_tracking_service),
):
    return habit_tracking_service.get_miss_by_habit_id(habit_id, token)
