from app.schemas.users import UserUpdate
from app.services.token_service import TokenService
from app.services.token_service import get_token_service
from app.services.user_service import get_user_service
from fastapi import Depends
from app.services.user_service import UserService
from fastapi import APIRouter

router = APIRouter(prefix="/users", tags = ["Users API"])

@router.get("/{username}")
def get_profile(
    username: str, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.get_profile(username, token)

@router.put("/{username}")
def update_profile(
    user_update : UserUpdate, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.update_profile(user_update, token)

@router.put("/{username}/email")
def update_email(
    email: str, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.update_email(email, token)

@router.put("/{username}/avatar")
def update_avatar(
    avatar_url : str, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.update_avatar(avatar_url, token)

@router.put("/{username}/timezone")
def update_timezone(
    timezone : str, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.update_timezone(timezone, token)

@router.delete("/{username}/delete")
def delete_account(
    user_id : int, 
    token : TokenService = Depends(get_token_service), 
    user_service : UserService = Depends(get_user_service)):

    return user_service.delete_account(user_id, token)