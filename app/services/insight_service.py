from datetime import datetime, timezone

from fastapi import Depends, HTTPException

from app.d1 import execute, fetch_one, fetch_page
from app.schemas.insights import InsightListResponse, InsightResponse
from app.services.user_service import UserService, get_user_service
from database import get_db


class InsightService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def list_insights(
        self, token: str, *, unread_only: bool = False, limit: int = 50, offset: int = 0
    ) -> InsightListResponse:
        user = await self.user_service.get_user_from_token(token)
        now = datetime.now(timezone.utc)
        where = "user_id = ? AND expires_at > ?"
        params: list = [user.id, now]
        if unread_only:
            where += " AND is_read = 0"
        total_row = await fetch_one(
            self.db,
            f"SELECT COUNT(*) AS total FROM ai_insights WHERE {where}",
            tuple(params),
        )
        total = int(total_row["total"]) if total_row is not None else 0
        rows = await fetch_page(
            self.db,
            f"SELECT * FROM ai_insights WHERE {where} ORDER BY generated_at DESC",
            tuple(params),
            limit=limit,
            offset=offset,
        )
        return InsightListResponse(
            items=[InsightResponse.model_validate(row) for row in rows],
            total=total,
        )

    async def mark_read(self, insight_id: int, token: str) -> dict:
        user = await self.user_service.get_user_from_token(token)
        insight = await fetch_one(
            self.db,
            "SELECT id FROM ai_insights WHERE id = ? AND user_id = ?",
            (insight_id, user.id),
        )
        if insight is None:
            raise HTTPException(status_code=404, detail="Insight not found")
        await execute(
            self.db,
            "UPDATE ai_insights SET is_read = 1 WHERE id = ?",
            (insight_id,),
        )
        return {"status": "success", "message": "Insight marked as read"}

    async def mark_all_read(self, token: str) -> dict:
        user = await self.user_service.get_user_from_token(token)
        now = datetime.now(timezone.utc)
        await execute(
            self.db,
            """
            UPDATE ai_insights
            SET is_read = 1
            WHERE user_id = ? AND is_read = 0 AND expires_at > ?
            """,
            (user.id, now),
        )
        return {"status": "success", "message": "All insights marked as read"}


async def get_insight_service(
    db=Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> InsightService:
    return InsightService(db, user_service)
