from app.schemas.auth import VerifyEmailRequest
from app.schemas.auth import LoginRequest
from app.schemas.auth import RefreshRequest
from app.schemas.auth import LogoutAllRequest
from app.schemas.auth import ForgetPasswordRequest
from app.schemas.auth import ResetPasswordRequest
from app.schemas.auth import ChangePasswordRequest
from fastapi import APIRouter, Depends
from app.schemas.users import UserCreate
from app.services.auth_service import AuthService, get_auth_service
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/auth", tags=["Auth API"])


@router.post("/register")
def register(
    user_create: UserCreate, auth_service: AuthService = Depends(get_auth_service)
):
    return auth_service.register_user(user_create)


@router.post("/login")
def login(body: LoginRequest, auth_service: AuthService = Depends(get_auth_service)):
    return auth_service.login_user(body.username, body.password)


@router.post("/refresh")
def refresh(
    body: RefreshRequest, auth_service: AuthService = Depends(get_auth_service)
):
    return auth_service.refresh_token(body.refresh_token)


@router.post("/logout")
def logout(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.logout_user(token)


@router.post("/logout-all")
def logout_all(
    body: LogoutAllRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.logout_all_devices(body.refresh_token)


@router.post("/forget-password")
def forget_password(
    body: ForgetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.forget_password(body.email)


@router.post("/verify-reset-token")
def verify_reset_token(
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.verify_reset_token(reset_token)


@router.post("/reset-password")
def reset_password(
    body: ResetPasswordRequest,
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.reset_password(reset_token, body.new_password)


@router.post("/change-password")
def change_password(
    body: ChangePasswordRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.change_password(token, body.current_password, body.new_password)


@router.post("/verify-email/send")
def send_verification_email(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.send_verification_email(token)


@router.post("/verify-email/confirm")
def verify_email(
    body: VerifyEmailRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.verify_email(body.verification_code, token)


@router.post("/verify-email/resend")
def resend_verification_email(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.resend_verification_email(token)
