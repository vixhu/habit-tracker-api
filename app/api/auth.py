from app.services.token_service import oauth2_scheme
from app.services.auth_service import AuthService
from app.services.auth_service import get_auth_service
from fastapi import Depends
from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags = ["Auth API"])

@router.post("/forget-password")
def forget_password(
    email : str,
    auth_service : AuthService = Depends(get_auth_service)):

    return auth_service.forget_password(email)

@router.post("/verify-reset-token")
def verify_reset_token(
    reset_token : str = Depends(oauth2_scheme),
    auth_service : AuthService = Depends(get_auth_service)):

    return auth_service.verify_reset_token(reset_token)

@router.post("/reset-password")
def reset_password(
    new_password : str,
    reset_token : str = Depends(oauth2_scheme),
    auth_service : AuthService = Depends(get_auth_service)):

    return auth_service.reset_password(reset_token, new_password)

@router.post("/change-password")
def change_password(
    current_password : str,
    new_password : str,
    token : str = Depends(oauth2_scheme),
    auth_service : AuthService = Depends(get_auth_service)):

    return auth_service.change_password(token, current_password, new_password)
