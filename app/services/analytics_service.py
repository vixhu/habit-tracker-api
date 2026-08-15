
from datetime import datetime, timedelta
from typing import List, Dict, Any
from app.database.db import Database
from fastapi import Depends
from app.dependencies import get_db

class AnalyticsService:
    def __init__(self, db: Database):
        self.db = db

    async def get_habit_stats(self, user_id: int, habit_id: int) -> Dict[str, Any]:
        habit_q = "SELECT * FROM habits WHERE id = ? AND user_id = ?"
        habit = await self.db.execute(habit_q, [habit_id, user_id])
        if not habit: return None
        
        comps_q = "SELECT * FROM habit_completions WHERE habit_id = ? AND user_id = ? ORDER BY completion_date DESC"
        completions = await self.db.execute(comps_q, [habit_id, user_id])
        
        current_streak = 0
        longest_streak = 0
        current_temp = 0
        
        today = datetime.utcnow().date()
        date_set = {c["completion_date"]: c for c in completions}
        
        # Simple daily streak logic for now (ignoring custom frequencies for brevity, can be expanded)
        check_date = today
        while True:
            d_str = check_date.strftime("%Y-%m-%d")
            c = date_set.get(d_str)
            if c:
                if c["status"] == "done":
                    current_streak += 1
                elif c["status"] == "miss":
                    if current_streak == 0 and check_date == today:
                        pass # Hasnt done today yet
                    else:
                        break
            else:
                if check_date < today:
                    break
            check_date -= timedelta(days=1)
            
        # Calculate longest streak
        for c in completions:
            if c["status"] == "done":
                current_temp += 1
                if current_temp > longest_streak:
                    longest_streak = current_temp
            elif c["status"] == "miss":
                current_temp = 0

        # Heatmap (last 90 days)
        heatmap = []
        for i in range(90):
            d = (today - timedelta(days=89 - i)).strftime("%Y-%m-%d")
            c = date_set.get(d)
            if c:
                heatmap.append({"date": d, "status": c["status"], "quantity": c.get("quantity_logged")})
            else:
                heatmap.append({"date": d, "status": "none", "quantity": None})
                
        # 30-day completion rate
        last_30 = [h for h in heatmap[-30:] if h["status"] != "none"]
        done_30 = len([h for h in last_30 if h["status"] == "done"])
        total_30 = len(last_30) if last_30 else 1
        rate = (done_30 / total_30) * 100 if last_30 else 0
        
        return {
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "completion_rate_30d": round(rate, 1),
            "heatmap": heatmap
        }

def get_analytics_service(db: Database = Depends(get_db)) -> AnalyticsService:
    return AnalyticsService(db)

