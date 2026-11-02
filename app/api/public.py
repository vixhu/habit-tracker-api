from fastapi import APIRouter, Depends

from app.services.user_service import UserService, get_user_service

router = APIRouter(prefix="/public", tags=["Public API"])


@router.get("/{username}")
def get_public_profile(
    username: str, user_service: UserService = Depends(get_user_service)
):
    return user_service.get_public_profile(username)
