from datetime import datetime, timezone

from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.models.ai_insights import AIInsight
from app.schemas.insights import InsightListResponse, InsightResponse
from app.services.user_service import UserService, get_user_service
from database import get_db


class InsightService:
    def __init__(self, db: Session, user_service: UserService):
        self.db = db
        self.user_service = user_service

    def list_insights(
        self, token: str, *, unread_only: bool = False, limit: int = 50, offset: int = 0
    ) -> InsightListResponse:
        user = self.user_service.get_user_from_token(token)
        now = datetime.now(timezone.utc)
        query = self.db.query(AIInsight).filter(
            AIInsight.user_id == user.id,
            AIInsight.expires_at > now,
        )
        if unread_only:
            query = query.filter(AIInsight.is_read == False)
        total = query.count()
        rows = (
            query.order_by(AIInsight.generated_at.desc())
            .offset(max(offset, 0))
            .limit(min(max(limit, 1), 100))
            .all()
        )
        return InsightListResponse(
            items=[InsightResponse.model_validate(row) for row in rows],
            total=total,
        )

    def mark_read(self, insight_id: int, token: str) -> dict:
        user = self.user_service.get_user_from_token(token)
        insight = (
            self.db.query(AIInsight)
            .filter(AIInsight.id == insight_id, AIInsight.user_id == user.id)
            .first()
        )
        if insight is None:
            raise HTTPException(status_code=404, detail="Insight not found")
        insight.is_read = True
        self.db.commit()
        return {"status": "success", "message": "Insight marked as read"}

    def mark_all_read(self, token: str) -> dict:
        user = self.user_service.get_user_from_token(token)
        now = datetime.now(timezone.utc)
        (
            self.db.query(AIInsight)
            .filter(
                AIInsight.user_id == user.id,
                AIInsight.is_read == False,
                AIInsight.expires_at > now,
            )
            .update({AIInsight.is_read: True})
        )
        self.db.commit()
        return {"status": "success", "message": "All insights marked as read"}


def get_insight_service(
    db: Session = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> InsightService:
    return InsightService(db, user_service)
