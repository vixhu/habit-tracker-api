from app.services.user_service import get_user_service
from fastapi import Depends
from app.services.user_service import UserService
from fastapi import APIRouter

router = APIRouter( tags = ["Public API"])

@router.get("/{username}")
def get_public_profile(
    username: str, 
    user_service : UserService = Depends(get_user_service)):

    return user_service.get_public_profile(username)