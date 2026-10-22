from app.services.token_service import get_token_service
from app.services.token_service import TokenService
from datetime import datetime
from app.schemas.habit_schedule import HabitScheduleReplace
from app.schemas.habit_schedule import HabitScheduleResponse
from ast import List
from app.models.habit_schedules import HabitSchedule
from fastapi import Depends
from fastapi import APIRouter
from app.services.habit_schedule_service import get_habit_schedule_service
from app.services.habit_schedule_service import HabitScheduleService

router = APIRouter(prefix="/habit-schedule", tags=["Habit Schedule API"])

@router.get("/get-all", response_model=HabitScheduleResponse)
def get_all_habit_schedules(
    token : TokenService = Depends(get_token_service),
    habit_schedule_service : HabitScheduleService = Depends(get_habit_schedule_service)):
    return habit_schedule_service.get_all_habit_schedules(token)

@router.get("/{id}", response_model=HabitScheduleResponse)
def get_habit_schedule_by_id(
    id : int,
    token : TokenService = Depends(get_token_service),
    habit_schedule_service : HabitScheduleService = Depends(get_habit_schedule_service)):
    return habit_schedule_service.get_habit_schedule_by_id(id, token)

@router.post("/create")
def create_habit_schedule(
    habit_schedule : HabitSchedule,
    token : TokenService = Depends(get_token_service),
    habit_schedule_service : HabitScheduleService = Depends(get_habit_schedule_service)):
    return habit_schedule_service.create_habit_schedule(habit_schedule, token)

@router.put("/replace")
def replace_habit_schedules(
    habit_schedule : HabitScheduleReplace,
    token : TokenService = Depends(get_token_service),
    habit_schedule_service : HabitScheduleService = Depends(get_habit_schedule_service)):
    return habit_schedule_service.replace_habit_schedules(habit_schedule, token)

@router.get("/get-schedules-for-a-date/{date}", response_model=List[HabitScheduleResponse])
def get_schedules_habits_for_a_date(
    date : datetime,
    token : TokenService = Depends(get_token_service),
    habit_schedule_service : HabitScheduleService = Depends(get_habit_schedule_service)):
    return habit_schedule_service.get_schedules_habits_for_a_date(date, token)