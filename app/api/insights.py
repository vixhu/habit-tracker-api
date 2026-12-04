from fastapi import APIRouter, Depends, Query

from app.schemas.insights import InsightListResponse
from app.schemas.users import MessageResponse
from app.services.insight_service import InsightService, get_insight_service
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("", response_model=InsightListResponse)
async def list_insights(
    unread_only: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    token: str = Depends(get_bearer_token),
    insight_service: InsightService = Depends(get_insight_service),
):
    return await insight_service.list_insights(
        token, unread_only=unread_only, limit=limit, offset=offset
    )


@router.patch("/{insight_id}/read", response_model=MessageResponse)
async def mark_insight_read(
    insight_id: int,
    token: str = Depends(get_bearer_token),
    insight_service: InsightService = Depends(get_insight_service),
):
    return await insight_service.mark_read(insight_id, token)


@router.post("/read-all", response_model=MessageResponse)
async def mark_all_insights_read(
    token: str = Depends(get_bearer_token),
    insight_service: InsightService = Depends(get_insight_service),
):
    return await insight_service.mark_all_read(token)
