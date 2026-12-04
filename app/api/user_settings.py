from fastapi import APIRouter, Depends

from app.schemas.user_settings import UserSettingsRequest, UserSettingsResponse
from app.schemas.users import MessageResponse
from app.services.token_service import get_bearer_token
from app.services.user_settings_service import (
    UserSettingsService,
    get_user_settings_service,
)

router = APIRouter(prefix="/user-settings", tags=["User Settings"])


@router.get("", response_model=UserSettingsResponse)
async def get_settings(
    token: str = Depends(get_bearer_token),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):
    return await user_settings_service.get_settings(token)


@router.put("", response_model=MessageResponse)
async def update_settings(
    settings_data: UserSettingsRequest,
    token: str = Depends(get_bearer_token),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):
    return await user_settings_service.update_settings(settings_data, token)


@router.post("/defaults", response_model=MessageResponse)
async def set_default_settings(
    token: str = Depends(get_bearer_token),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):
    return await user_settings_service.set_default_settings(token)
