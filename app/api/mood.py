from fastapi import APIRouter, Depends, Query

from app.schemas.mood_logs import MoodLogCreate, MoodLogOut
from app.services.mood_service import MoodService, get_mood_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/mood", tags=["Mood API"])


@router.get("/", response_model=list[MoodLogOut])
async def list_moods(
    from_date: str | None = Query(default=None, alias="from", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    to_date: str | None = Query(default=None, alias="to", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    token: str = Depends(get_bearer_token),
    mood_service: MoodService = Depends(get_mood_service),
):
    return await mood_service.list_moods(token, from_date, to_date)


@router.get("/{log_date}", response_model=MoodLogOut)
async def get_mood(
    log_date: str,
    token: str = Depends(get_bearer_token),
    mood_service: MoodService = Depends(get_mood_service),
):
    return await mood_service.get_mood(token, log_date)


@router.post("/")
async def log_mood(
    mood_data: MoodLogCreate,
    token: str = Depends(get_bearer_token),
    mood_service: MoodService = Depends(get_mood_service),
):
    return await mood_service.log_mood(mood_data, token)
