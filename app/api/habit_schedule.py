from datetime import datetime

from fastapi import APIRouter, Depends

from app.schemas.habit_schedule import (
    HabitScheduleCreate,
    HabitScheduleReplace,
    HabitScheduleResponse,
    HabitScheduleUpdate,
)
from app.services.habit_schedule_service import (
    HabitScheduleService,
    get_habit_schedule_service,
)
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/habit-schedule", tags=["Habit Schedule API"])


@router.get("/get-all", response_model=list[HabitScheduleResponse])
async def get_all_habit_schedules(
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_all_habit_schedules(token)


@router.get(
    "/get-schedules-for-a-date/{date}", response_model=list[HabitScheduleResponse]
)
async def get_schedules_habits_for_a_date(
    date: datetime,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_schedules_habits_for_a_date(date, token)


@router.post("/create")
async def create_habit_schedule(
    habit_schedule: HabitScheduleCreate,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.create_habit_schedule(habit_schedule, token)


@router.put("/replace")
async def replace_habit_schedules(
    habit_schedule: HabitScheduleReplace,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.replace_habit_schedules(habit_schedule, token)


@router.get("/{id}", response_model=HabitScheduleResponse)
async def get_habit_schedule_by_id(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_habit_schedule_by_id(id, token)


@router.put("/{id}")
async def update_habit_schedule(
    id: int,
    habit_schedule: HabitScheduleUpdate,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    payload = habit_schedule.model_copy(update={"id": id})
    return await habit_schedule_service.update_schedule(payload, token)


@router.delete("/{id}")
async def delete_habit_schedule(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.delete_schedule(id, token)
