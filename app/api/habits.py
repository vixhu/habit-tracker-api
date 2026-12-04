from fastapi import APIRouter, Depends

from app.schemas.habits import HabitCreate, HabitResponse, HabitUpdate
from app.schemas.users import MessageResponse
from app.services.habit_service import HabitService, get_habit_service
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.post("", response_model=MessageResponse, status_code=201)
async def create_habit(
    habit_data: HabitCreate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.create_habit(habit_data, token)


@router.get("", response_model=list[HabitResponse])
async def get_all_habits(
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_all_habits(token)


@router.get("/archived", response_model=list[HabitResponse])
async def get_archived_habits(
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_archived_habits(token)


@router.get("/completed", response_model=list[HabitResponse])
async def get_completed_habits(
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_completed_habits(token)


@router.get("/{habit_id}", response_model=HabitResponse)
async def get_habit_by_id(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_habit_by_id(habit_id, token)


@router.put("/{habit_id}", response_model=MessageResponse)
async def update_habit(
    habit_id: int,
    habit_data: HabitUpdate,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    payload = habit_data.model_copy(update={"id": habit_id})
    return await habit_service.update_habit(payload, token)


@router.patch("/{habit_id}/archive", response_model=MessageResponse)
async def archive_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.archive_habit(habit_id, token)


@router.patch("/{habit_id}/restore", response_model=MessageResponse)
async def restore_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.restore_habit(habit_id, token)


@router.delete("/{habit_id}", response_model=MessageResponse)
async def delete_habit(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.delete_habit(habit_id, token)
