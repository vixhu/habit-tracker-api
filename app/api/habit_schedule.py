from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends

from app.schemas.habit_schedule import (
    HabitScheduleCreate,
    HabitScheduleReplace,
    HabitScheduleResponse,
)
from app.services.habit_schedule_service import (
    HabitScheduleService,
    get_habit_schedule_service,
)
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/habit-schedule", tags=["Habit Schedule API"])


@router.get("/get-all", response_model=HabitScheduleResponse)
def get_all_habit_schedules(
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return habit_schedule_service.get_all_habit_schedules(token)


@router.get("/{id}", response_model=HabitScheduleResponse)
def get_habit_schedule_by_id(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return habit_schedule_service.get_habit_schedule_by_id(id, token)


@router.post("/create")
def create_habit_schedule(
    habit_schedule: HabitScheduleCreate,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return habit_schedule_service.create_habit_schedule(habit_schedule, token)


@router.put("/replace")
def replace_habit_schedules(
    habit_schedule: HabitScheduleReplace,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return habit_schedule_service.replace_habit_schedules(habit_schedule, token)


@router.get(
    "/get-schedules-for-a-date/{date}", response_model=list[HabitScheduleResponse]
)
def get_schedules_habits_for_a_date(
    date: datetime,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return habit_schedule_service.get_schedules_habits_for_a_date(date, token)
