from fastapi import APIRouter, Depends
from typing import List, Dict, Any
from app.dependencies import get_current_user
from app.services.habit_service import HabitService, get_habit_service
from app.schemas.habits import HabitCreate, HabitUpdate
from app.schemas.habit_completions import HabitCompletionCreate

router = APIRouter(prefix="/habits", tags=["Habits API"])

@router.get("/")
async def list_habits(
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.get_user_habits(user_id)

@router.post("/")
async def create_habit(
    habit_in: HabitCreate,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.create_habit(user_id, habit_in)

@router.get("/{habit_id}")
async def get_habit(
    habit_id: int,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.get_habit(habit_id, user_id)

@router.put("/{habit_id}")
async def update_habit(
    habit_id: int,
    habit_in: HabitUpdate,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.update_habit(habit_id, user_id, habit_in)

@router.delete("/{habit_id}")
async def delete_habit(
    habit_id: int,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.delete_habit(habit_id, user_id)

@router.post("/{habit_id}/completions")
async def log_habit_action(
    habit_id: int,
    log_data: HabitCompletionCreate,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    return await habit_service.log_habit_action(habit_id, user_id, log_data)
