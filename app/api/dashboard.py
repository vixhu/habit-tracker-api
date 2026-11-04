from app.schemas.dashboard import RecentActivityResponse
from app.schemas.dashboard import AtRiskHabitsResponse
from app.schemas.dashboard import UpcomingHabitsResponse
from app.schemas.dashboard import WeeklyDashboardResponse
from app.schemas.dashboard import TodaysCompletionsSummary
from app.schemas.dashboard import DailyHabitsStreakResponse
from app.schemas.dashboard import TodaysDashboardResponse
from datetime import date
from fastapi import APIRouter, Depends
from app.services.dashboard_service import DashboardService, get_dashboard_service
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/dashboard", tags=["Dashboard API"])


@router.get("/today", response_model=TodaysDashboardResponse)
def get_todays_dashboard(
    date: date | None = None,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_todays_dashboard(token, date)


@router.get("/daily-streaks", response_model=DailyHabitsStreakResponse)
def get_daily_habits_streak(
    date: date | None = None,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_daily_habits_streak(token, date)


@router.get("/today/completions-summary", response_model=TodaysCompletionsSummary)
def get_todays_completions_summary(
    date: date | None = None,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_todays_completions_summary(token, date)


@router.get("/weekly", response_model=WeeklyDashboardResponse)
def get_weekly_dashboard(
    week_start: date | None = None,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_weekly_dashboard(token, week_start)


@router.get("/upcoming", response_model=UpcomingHabitsResponse)
def get_upcoming_habits(
    days: int = 7,
    include_today_pending: bool = True,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_upcoming_habits(
        token, days=days, include_today_pending=include_today_pending
    )


@router.get("/at-risk", response_model=AtRiskHabitsResponse)
def get_at_risk_habits(
    date: date | None = None,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_at_risk_habits(token, date)


@router.get("/recent-activity", response_model=RecentActivityResponse)
def get_recent_activity(
    limit: int = 10,
    token: str = Depends(oauth2_scheme),
    dashboard_service: DashboardService = Depends(get_dashboard_service),
):
    return dashboard_service.get_recent_activity(token, limit)
