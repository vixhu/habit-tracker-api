from fastapi import Depends

from app.services.habit_service import HabitService, get_habit_service


class DashboardService:
    def __init__(self, habit_service: HabitService):
        self.habit_service = habit_service

    async def get_summary(self, token: str, days: int = 14):
        user = await self.habit_service.user_service.get_user_from_token(token)
        habits = await self.habit_service.get_all_habits(token)
        completions = await self.habit_service.get_recent_completions(user["id"], days)

        completions_by_habit = {}
        for completion in completions:
            habit_id = completion["habit_id"]
            completions_by_habit.setdefault(habit_id, []).append(completion["completion_date"])

        return {
            "habits": habits,
            "completions": completions,
            "completions_by_habit": completions_by_habit,
            "days_fetched": days,
        }


def get_dashboard_service(
    habit_service: HabitService = Depends(get_habit_service),
) -> DashboardService:
    return DashboardService(habit_service)
