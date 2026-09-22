from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.services.user_service import UserService, get_user_service


class AnalyticsService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def get_habit_stats(self, habit_id: int, token: str):
        user = await self.user_service.get_user_from_token(token)
        habit = await self.db.execute(
            "SELECT id FROM habits WHERE id = ? AND user_id = ?",
            [habit_id, user["id"]],
        )
        if not habit:
            raise HTTPException(status_code=404, detail="Habit not found")

        completions = await self.db.execute(
            "SELECT * FROM habit_completions WHERE habit_id = ? AND user_id = ? ORDER BY completion_date DESC",
            [habit_id, user["id"]],
        )

        current_streak = 0
        longest_streak = 0
        current_temp = 0
        today = datetime.now(timezone.utc).date()
        date_set = {completion["completion_date"]: completion for completion in completions}

        check_date = today
        while True:
            day = check_date.strftime("%Y-%m-%d")
            completion = date_set.get(day)
            if completion:
                if completion["status"] == "done":
                    current_streak += 1
                elif completion["status"] == "miss":
                    if not (current_streak == 0 and check_date == today):
                        break
            elif check_date < today:
                break
            check_date -= timedelta(days=1)

        for completion in completions:
            if completion["status"] == "done":
                current_temp += 1
                if current_temp > longest_streak:
                    longest_streak = current_temp
            elif completion["status"] == "miss":
                current_temp = 0

        heatmap = []
        for index in range(90):
            day = (today - timedelta(days=89 - index)).strftime("%Y-%m-%d")
            completion = date_set.get(day)
            if completion:
                heatmap.append({
                    "date": day,
                    "status": completion["status"],
                    "quantity": completion.get("quantity_logged"),
                })
            else:
                heatmap.append({"date": day, "status": "none", "quantity": None})

        last_30 = [day for day in heatmap[-30:] if day["status"] != "none"]
        done_30 = len([day for day in last_30 if day["status"] == "done"])
        rate = (done_30 / len(last_30)) * 100 if last_30 else 0

        return {
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "completion_rate_30d": round(rate, 1),
            "heatmap": heatmap,
        }


def get_analytics_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> AnalyticsService:
    return AnalyticsService(db, user_service)
