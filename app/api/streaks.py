from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.streaks import (
    CompletionRateResponse,
    ConsistencyScoreResponse,
    LongestStreakResponse,
    StreakCountResponse,
    StreakHistoryResponse,
    WeeklySuccessRateResponse,
)
from app.services.streak_service import StreakService, get_streak_service
from app.services.token_service import get_bearer_token

router = APIRouter(tags=["Streaks"])


@router.get(
    "/habits/{habit_id}/streaks/current",
    response_model=StreakCountResponse,
    description="Current streak as of today (user timezone) or optional as_of_date.",
)
async def get_current_streak(
    habit_id: int,
    as_of_date: date | None = None,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_current_streak(habit_id, token, as_of_date)


@router.get(
    "/habits/{habit_id}/streaks/longest",
    response_model=LongestStreakResponse,
)
async def get_longest_streak(
    habit_id: int,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_longest_streak(habit_id, token)


@router.get(
    "/habits/{habit_id}/streaks/date/{as_of_date}",
    response_model=StreakCountResponse,
)
async def get_streak_at_date(
    habit_id: int,
    as_of_date: date,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_streak_at_date(habit_id, token, as_of_date)


@router.get(
    "/habits/{habit_id}/streaks/history",
    response_model=StreakHistoryResponse,
    description="Daily streak history; defaults to last 30 days if dates omitted.",
)
async def get_streak_history(
    habit_id: int,
    from_date: date | None = None,
    to_date: date | None = None,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_streak_history(habit_id, token, from_date, to_date)


@router.get(
    "/habits/{habit_id}/streaks/completion-rate",
    response_model=CompletionRateResponse,
    description="Completion rate over scheduled days; defaults to the last 30 days.",
)
async def get_completion_rate(
    habit_id: int,
    from_date: date | None = None,
    to_date: date | None = None,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_completion_rate(habit_id, token, from_date, to_date)


@router.get(
    "/habits/{habit_id}/streaks/consistency-score",
    response_model=ConsistencyScoreResponse,
    description="Consistency score (0–100); defaults to the last 30 days.",
)
async def get_consistency_score(
    habit_id: int,
    from_date: date | None = None,
    to_date: date | None = None,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_consistency_score(
        habit_id, token, from_date, to_date
    )


@router.get(
    "/habits/{habit_id}/streaks/weekly-success-rate",
    response_model=WeeklySuccessRateResponse,
    description="Weekly success rate for the week containing week_start.",
)
async def get_weekly_success_rate(
    habit_id: int,
    week_start: date,
    token: str = Depends(get_bearer_token),
    streak_service: StreakService = Depends(get_streak_service),
):
    return await streak_service.get_weekly_success_rate(habit_id, token, week_start)
