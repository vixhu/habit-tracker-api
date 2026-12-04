from fastapi import APIRouter, Depends

from app.schemas.user_settings import UserSettingsRequest, UserSettingsResponse
from app.services.token_service import oauth2_scheme
from app.services.user_settings_service import (
    UserSettingsService,
    get_user_settings_service,
)

router = APIRouter(prefix="/user-settings", tags=["User Settings API"])


@router.get("/", response_model=UserSettingsResponse)
def get_settings(
    token: str = Depends(oauth2_scheme),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):

    return user_settings_service.get_settings(token)


@router.put("/")
def update_settings(
    settings_data: UserSettingsRequest,
    token: str = Depends(oauth2_scheme),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):
    return user_settings_service.update_settings(settings_data, token)


@router.post("/default-settings")
def set_default_settings(
    token: str = Depends(oauth2_scheme),
    user_settings_service: UserSettingsService = Depends(get_user_settings_service),
):
    return user_settings_service.set_default_settings(token)
