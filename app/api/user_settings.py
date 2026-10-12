from app.schemas.user_settings import UserSettingsRequest
from app.schemas.user_settings import UserSettingsResponse
from app.services.user_settings import UserSettingsService
from app.services.user_settings import get_user_settings_service
from fastapi import Depends
from fastapi import APIRouter

router = APIRouter(prefix="/user-settings", tags = ["User Settings API"])

@router.get("/", response_model=UserSettingsResponse)
def get_settings(
    token : str,
    user_settings_service : UserSettingsService = Depends(get_user_settings_service)):

    return user_settings_service.get_settings(token)

@router.put("/")
def update_settings(
    token : str,
    settings_data : UserSettingsRequest,
    user_settings_service : UserSettingsService = Depends(get_user_settings_service)):
    return user_settings_service.update_settings(settings_data, token)


@router.post("/default-settings")
def set_default_settings(
    token : str,
    user_settings_service : UserSettingsService = Depends(get_user_settings_service)):
    return user_settings_service.set_default_settings(token)