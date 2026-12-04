from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_schedule import (
    HabitScheduleCreate,
    HabitScheduleReplace,
    HabitScheduleResponse,
    HabitScheduleUpdate,
)
from app.schemas.users import MessageResponse
from app.services.habit_schedule_service import (
    HabitScheduleService,
    get_habit_schedule_service,
)
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/habit-schedules", tags=["Habit Schedules"])


@router.get("", response_model=list[HabitScheduleResponse])
async def get_all_habit_schedules(
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_all_habit_schedules(token)


@router.get("/date/{schedule_date}", response_model=list[HabitScheduleResponse])
async def get_schedules_habits_for_a_date(
    schedule_date: date,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_schedules_habits_for_a_date(
        schedule_date, token
    )


@router.post("", response_model=MessageResponse, status_code=201)
async def create_habit_schedule(
    habit_schedule: HabitScheduleCreate,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.create_habit_schedule(habit_schedule, token)


@router.put("/habits/{habit_id}", response_model=MessageResponse)
async def replace_habit_schedules(
    habit_id: int,
    habit_schedule: HabitScheduleReplace,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    payload = habit_schedule.model_copy(update={"habit_id": habit_id})
    return await habit_schedule_service.replace_habit_schedules(payload, token)


@router.get("/{schedule_id}", response_model=HabitScheduleResponse)
async def get_habit_schedule_by_id(
    schedule_id: int,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.get_habit_schedule_by_id(schedule_id, token)


@router.put("/{schedule_id}", response_model=MessageResponse)
async def update_habit_schedule(
    schedule_id: int,
    habit_schedule: HabitScheduleUpdate,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    payload = habit_schedule.model_copy(update={"id": schedule_id})
    return await habit_schedule_service.update_schedule(payload, token)


@router.delete("/{schedule_id}", response_model=MessageResponse)
async def delete_habit_schedule(
    schedule_id: int,
    token: str = Depends(get_bearer_token),
    habit_schedule_service: HabitScheduleService = Depends(get_habit_schedule_service),
):
    return await habit_schedule_service.delete_schedule(schedule_id, token)
