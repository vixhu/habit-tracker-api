from fastapi import APIRouter, Depends, Header, Query

from app.schemas.reporting import DashboardSummary
from app.services.dashboard_service import DashboardService, get_dashboard_service
from app.services.token_service import get_bearer_token


router = APIRouter(prefix="/dashboard", tags=["Dashboard API"])


@router.get("/summary", response_model=DashboardSummary)
async def get_dashboard_summary(
    days: int = Query(default=14, ge=1, le=90),
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
    x_timezone: str | None = Header(default=None),
):
    return await dashboard_service.get_summary(token, days, x_timezone)
