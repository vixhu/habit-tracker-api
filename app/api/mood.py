from fastapi import APIRouter, Depends

from app.schemas.mood_logs import MoodLogCreate
from app.services.mood_service import MoodService, get_mood_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/mood", tags=["Mood API"])


@router.post("/")
async def log_mood(
    mood_data: MoodLogCreate,
    token: str = Depends(get_bearer_token),
    mood_service: MoodService = Depends(get_mood_service),
):
    return await mood_service.log_mood(mood_data, token)
