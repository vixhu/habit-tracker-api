from fastapi import APIRouter, Depends
from typing import Dict, Any, List
from app.dependencies import get_current_user
from app.services.habit_service import HabitService, get_habit_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard API"])

@router.get("/summary")
async def get_dashboard_summary(
    days: int = 14,
    user_id: int = Depends(get_current_user),
    habit_service: HabitService = Depends(get_habit_service)
):
    """
    Returns a unified payload for the dashboard.
    - Active habits
    - Completions in the last `days`
    """
    habits = await habit_service.get_user_habits(user_id)
    completions = await habit_service.get_recent_completions(user_id, days)
    
    # Optional: Group completions by habit_id to make it easier for frontend
    completions_by_habit = {}
    for comp in completions:
        h_id = comp["habit_id"]
        if h_id not in completions_by_habit:
            completions_by_habit[h_id] = []
        completions_by_habit[h_id].append(comp["completion_date"])
        
    return {
        "habits": habits,
        "completions": completions,
        "completions_by_habit": completions_by_habit,
        "days_fetched": days
    }
