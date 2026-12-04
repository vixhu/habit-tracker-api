from fastapi import APIRouter, Depends

from app.schemas.habits import HabitCreate, HabitResponse, HabitUpdate
from app.services.habit_service import HabitService, get_habit_service
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/habits", tags=["Habits API"])


@router.post("/create")
async def create_habit(
    habit_data: HabitCreate,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.create_habit(habit_data, token)


@router.get("/get-all", response_model=list[HabitResponse])
async def get_all_habits(
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_all_habits(token)


@router.get("/get-archive", response_model=list[HabitResponse])
async def get_archived_habits(
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_archived_habits(token)


@router.get("/get-completed", response_model=list[HabitResponse])
async def get_completed_habits(
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_completed_habits(token)


@router.get("/{id}", response_model=HabitResponse)
async def get_habit_by_id(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.get_habit_by_id(id, token)


@router.put("/update")
async def update_habit(
    habit_data: HabitUpdate,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.update_habit(habit_data, token)


@router.post("/archive/{id}")
async def archive_habit(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.archive_habit(id, token)


@router.put("/restore/{id}")
async def restore_habit(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.restore_habit(id, token)


@router.delete("/delete/{id}")
async def delete_habit(
    id: int,
    token: str = Depends(oauth2_scheme),
    habit_service: HabitService = Depends(get_habit_service),
):
    return await habit_service.delete_habit(id, token)
