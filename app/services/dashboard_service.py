from datetime import timedelta

from fastapi import Depends

from app.services.habit_service import HabitService, get_habit_service, normalize_habit
from app.services.schedule import (
    classify_completion,
    counts_as_done,
    index_completions,
    is_due_on,
    local_today,
    rate_between,
    streak_pair,
)


class DashboardService:
    def __init__(self, habit_service: HabitService):
        self.habit_service = habit_service

    async def get_summary(self, token: str, days: int = 14, tz_name: str | None = None):
        user = await self.habit_service.user_service.get_user_from_token(token)
        today = local_today(tz_name)
        start = today - timedelta(days=max(days, 1) - 1)
        habit_rows = await self.habit_service.db.execute(
            "SELECT * FROM habits WHERE user_id = ? AND is_archived = ?",
            [user["id"], False],
        )
        habits = []
        for row in habit_rows:
            habit = normalize_habit(dict(row))
            if habit.get("is_active"):
                habits.append(habit)

        history_start = (today - timedelta(days=400)).isoformat()
        completion_rows = await self.habit_service.db.execute(
            "SELECT * FROM habit_completions WHERE user_id = ? AND completion_date >= ?",
            [user["id"], history_start],
        )
        by_habit: dict[int, list] = {}
        for row in completion_rows:
            by_habit.setdefault(row["habit_id"], []).append(row)
        indexed = {habit["id"]: index_completions(by_habit.get(habit["id"], [])) for habit in habits}

        mood_rows = await self.habit_service.db.execute(
            "SELECT * FROM mood_logs WHERE user_id = ? AND log_date >= ? AND log_date <= ?",
            [user["id"], start.isoformat(), today.isoformat()],
        )
        mood_by_date = {str(row["log_date"])[:10]: row for row in mood_rows}

        by_day = []
        done_count = 0
        due_count = 0
        day_kinds = []
        day = start
        while day <= today:
            due = done = skipped = 0
            open_only = True
            missed = False
            any_done = False
            for habit in habits:
                completion = indexed[habit["id"]].get(day)
                if not is_due_on(habit, day, indexed[habit["id"]]):
                    continue
                due += 1
                if completion is None and day == today:
                    continue
                open_only = False
                kind = classify_completion(habit, completion)
                if kind == "done" or counts_as_done(habit, completion):
                    done += 1
                    any_done = True
                elif completion and str(completion.get("status") or "").lower() == "skipped":
                    skipped += 1
                elif kind == "miss":
                    missed = True
            if due == 0:
                day_kinds.append("neutral")
            elif missed:
                day_kinds.append("miss")
            elif open_only:
                day_kinds.append("open")
            elif any_done:
                day_kinds.append("done")
            else:
                day_kinds.append("neutral")

            mood = mood_by_date.get(day.isoformat())
            by_day.append({
                "date": day.isoformat(),
                "due": due,
                "done": done,
                "skipped": skipped,
                "mood": mood["mood"] if mood else None,
                "energy": mood["energy"] if mood else None,
            })
            done_count += done
            due_count += due
            day += timedelta(days=1)

        current, best = _streaks(day_kinds)
        moods = [row["mood"] for row in by_day if row["mood"] is not None]
        energies = [row["energy"] for row in by_day if row["energy"] is not None]
        habit_stats = []
        for habit in habits:
            rows = by_habit.get(habit["id"], [])
            current_streak, _best_streak = streak_pair(habit, rows, today)
            habit_stats.append({
                "id": habit["id"],
                "name": habit["name"],
                "rate": rate_between(habit, rows, today, days),
                "streak": current_streak,
                "color": habit.get("color"),
                "icon": habit.get("icon"),
            })

        return {
            "days": days,
            "completion_rate": (done_count / due_count) if due_count else 0.0,
            "current_streak": current,
            "best_streak": best,
            "done_count": done_count,
            "due_count": due_count,
            "mood_avg": (sum(moods) / len(moods)) if moods else None,
            "energy_avg": (sum(energies) / len(energies)) if energies else None,
            "by_day": by_day,
            "habits": habit_stats,
        }


def _streaks(kinds: list[str]) -> tuple[int, int]:
    best = 0
    run = 0
    for kind in kinds:
        if kind == "done":
            run += 1
            best = max(best, run)
        elif kind == "neutral" or kind == "open":
            continue
        else:
            run = 0
    current = 0
    for kind in reversed(kinds):
        if kind == "open":
            continue
        if kind == "done":
            current += 1
            continue
        if kind == "neutral":
            continue
        break
    return current, best


def get_dashboard_service(
    habit_service: HabitService = Depends(get_habit_service),
) -> DashboardService:
    return DashboardService(habit_service)
