from fastapi import APIRouter, Depends

from app.schemas.users import PublicProfileResponse
from app.services.user_service import UserService, get_user_service

router = APIRouter(prefix="/public", tags=["Public Profiles"])


@router.get("/{username}", response_model=PublicProfileResponse)
async def get_public_profile(
    username: str, user_service: UserService = Depends(get_user_service)
):
    return await user_service.get_public_profile(username)
