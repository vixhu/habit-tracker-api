
from fastapi import APIRouter, Depends
from app.dependencies import get_current_user
from app.services.analytics_service import AnalyticsService, get_analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics API"])

@router.get("/habits/{habit_id}")
async def get_habit_analytics(
    habit_id: int,
    user_id: int = Depends(get_current_user),
    analytics_service: AnalyticsService = Depends(get_analytics_service)
):
    return await analytics_service.get_habit_stats(user_id, habit_id)

