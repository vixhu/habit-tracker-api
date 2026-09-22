from datetime import timedelta

from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.services.habit_service import normalize_habit
from app.services.schedule import index_completions, local_today, rate_between, streak_pair, week_start
from app.services.user_service import UserService, get_user_service


class AnalyticsService:
    """Streak math lives in schedule.py. See that module for the streak rule."""

    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def get_habit_stats(self, habit_id: int, token: str, tz_name: str | None = None):
        user = await self.user_service.get_user_from_token(token)
        rows = await self.db.execute(
            "SELECT * FROM habits WHERE id = ? AND user_id = ?",
            [habit_id, user["id"]],
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Habit not found")
        habit = normalize_habit(dict(rows[0]))
        if not habit.get("time_slot"):
            habit["time_slot"] = "anytime"

        completions = await self.db.execute(
            "SELECT * FROM habit_completions WHERE habit_id = ? AND user_id = ? ORDER BY completion_date ASC",
            [habit_id, user["id"]],
        )
        today = local_today(tz_name)
        current_streak, best_streak = streak_pair(habit, completions, today)
        indexed = index_completions(completions)

        # 16 full weeks ending this week, Monday-aligned, so the UI heatmap fits.
        start = week_start(today) - timedelta(days=15 * 7)
        heatmap = []
        quantity = []
        day = start
        while day <= today:
            completion = indexed.get(day)
            if completion:
                logged = completion.get("quantity_logged")
                heatmap.append({
                    "date": day.isoformat(),
                    "status": str(completion.get("status") or "none"),
                    "quantity_logged": logged,
                })
                if logged is not None:
                    quantity.append({"date": day.isoformat(), "value": logged})
            else:
                heatmap.append({
                    "date": day.isoformat(),
                    "status": "none",
                    "quantity_logged": None,
                })
            day += timedelta(days=1)

        return {
            "habit": habit,
            "current_streak": current_streak,
            "best_streak": best_streak,
            "rate_7": rate_between(habit, completions, today, 7),
            "rate_30": rate_between(habit, completions, today, 30),
            "rate_90": rate_between(habit, completions, today, 90),
            "heatmap": heatmap,
            "quantity": quantity,
        }


def get_analytics_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> AnalyticsService:
    return AnalyticsService(db, user_service)
