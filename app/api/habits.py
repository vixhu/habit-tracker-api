from app.services.token_service import get_token_service
from app.services.token_service import TokenService
from app.schemas.habits import HabitUpdate
from app.schemas.habits import HabitResponse
from app.services.habit_service import get_habit_service
from fastapi import Depends
from app.services.habit_service import HabitService
from app.schemas.habits import HabitCreate
from fastapi import APIRouter

router = APIRouter(prefix="/habits", tags=["Habits API"])

@router.post("/create")
def create_habit(
    habit_data : HabitCreate,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.create_habit(habit_data, token)

@router.post("/{id}", response_model=HabitResponse)
def get_habit_by_id(
    id : int,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.get_habit_by_id(id, token)

@router.get("/get-all", response_model=list[HabitResponse])
def get_all_habits(
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.get_all_habits(token)

@router.put("/update")
def update_habit(
    habit_data : HabitUpdate,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.update_habit(habit_data, token)

@router.post("/archive/{id}")
def archive_habit(
    id : int,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.archive_habit(id, token)

@router.put("/restore/{id}")
def restore_habit(
    id : int,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.restore_habit(id, token)

@router.delete("/delete/{id}")
def delete_habit(
    id : int,
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.delete_habit(id, token)

@router.get("/get-archive")
def get_archived_habits(
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.get_archived_habits(token)

@router.get("/get-completed")
def get_completed_habits(
    token : TokenService = Depends(get_token_service),
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.get_completed_habits(token)