from app.services.habit_tracking_service import get_habit_tracking_service
from app.services.habit_tracking_service import HabitTrackingService
from fastapi import APIRouter
from app.models.habit_completions import HabitCompletion
from fastapi import HTTPException
from app.services.user_service import get_user_service
from fastapi import Depends
from database import get_db
from datetime import datetime
from datetime import timezone
from app.models.habit_completions import HabitCompletion
from app.services.user_service import UserService
from sqlalchemy.orm import Session

router = APIRouter(prefix="/habit-tracking", tags=["Habit Tracking API"])


@router.post("/skip-habit/{habit_id}")
def skip_habit(
    habit_id : int,
    token : str,
    habit_tracking_service : HabitTrackingService = Depends(get_habit_tracking_service)):
    return habit_tracking_service.skip_habit(habit_id, token)