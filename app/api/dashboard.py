from datetime import date

from fastapi import APIRouter, Depends, Query

from app.schemas.dashboard import (
    AtRiskHabitsResponse,
    DailyHabitsStreakResponse,
    RecentActivityResponse,
    TodaysCompletionsSummary,
    TodaysDashboardResponse,
    UpcomingHabitsResponse,
    WeeklyDashboardResponse,
)
from app.services.dashboard_service import DashboardService, get_dashboard_service
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/today", response_model=TodaysDashboardResponse)
async def get_todays_dashboard(
    date: date | None = None,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_todays_dashboard(token, date)


@router.get("/daily-streaks", response_model=DailyHabitsStreakResponse)
async def get_daily_habits_streak(
    date: date | None = None,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_daily_habits_streak(token, date)


@router.get("/today/completions-summary", response_model=TodaysCompletionsSummary)
async def get_todays_completions_summary(
    date: date | None = None,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_todays_completions_summary(token, date)


@router.get("/weekly", response_model=WeeklyDashboardResponse)
async def get_weekly_dashboard(
    week_start: date | None = None,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_weekly_dashboard(token, week_start)


@router.get("/upcoming", response_model=UpcomingHabitsResponse)
async def get_upcoming_habits(
    days: int = Query(default=7, ge=1, le=31),
    include_today_pending: bool = True,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_upcoming_habits(
        token, days=days, include_today_pending=include_today_pending
    )


@router.get("/at-risk", response_model=AtRiskHabitsResponse)
async def get_at_risk_habits(
    date: date | None = None,
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_at_risk_habits(token, date)


@router.get("/recent-activity", response_model=RecentActivityResponse)
async def get_recent_activity(
    limit: int = Query(default=10, ge=1, le=100),
    token: str = Depends(get_bearer_token),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return await dashboard_service.get_recent_activity(token, limit)
