from app.services.habit_service import get_habit_service
from fastapi import Depends
from app.services.habit_service import HabitService
from app.schemas.habits import HabitCreate
from fastapi import APIRouter

router = APIRouter(prefix="/habits", tags=["Habits API"])

@router.post("/create")
def create_habit(
    habit_data : HabitCreate,
    token : str,
    habit_service : HabitService = Depends(get_habit_service)):
    return habit_service.create_habit(habit_data, token)

@router.post("/{id}")