from fastapi import APIRouter, Depends

from app.services.analytics_service import AnalyticsService, get_analytics_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/analytics", tags=["Analytics API"])


@router.get("/habits/{habit_id}")
async def get_habit_analytics(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    analytics_service: AnalyticsService = Depends(get_analytics_service),
):
    return await analytics_service.get_habit_stats(habit_id, token)
