from fastapi import APIRouter, Depends

from app.schemas.auth import (
    ChangePasswordRequest,
    ForgetPasswordRequest,
    LoginRequest,
    LogoutAllRequest,
    RefreshRequest,
    ResetPasswordRequest,
    VerifyEmailRequest,
)
from app.schemas.availability import AvailabilityResponse
from app.schemas.session import SessionListResponse
from app.schemas.user import MessageResponse, UserCreate, UserPrivate
from app.services.auth_service import AuthService, get_auth_service
from app.services.token_service import get_bearer_token

router = APIRouter(prefix="/auth", tags=["Auth API"])


@router.get("/me", response_model=UserPrivate)
def get_me(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.get_current_user(token)


@router.get("/check-username", response_model=AvailabilityResponse)
def check_username(
    username: str,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.check_username_available(username)


@router.get("/check-email", response_model=AvailabilityResponse)
def check_email(
    email: str,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.check_email_available(email)


@router.get("/sessions", response_model=SessionListResponse)
def list_sessions(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.list_sessions(token)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
def revoke_session(
    session_id: int,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.revoke_session(session_id, token)


@router.post("/register", response_model=MessageResponse)
def register(
    user_create: UserCreate,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.register_user(user_create)


@router.post("/login")
def login(
    body: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.login_user(body.username, body.password)


@router.post("/refresh")
def refresh(
    body: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.refresh_token(body.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.logout_user(token)


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(
    body: LogoutAllRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.logout_all_devices(body.refresh_token)


@router.post("/forget-password", response_model=MessageResponse)
def forget_password(
    body: ForgetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.forget_password(body.email)


@router.post("/verify-reset-token", response_model=MessageResponse)
def verify_reset_token(
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.verify_reset_token(reset_token)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    body: ResetPasswordRequest,
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.reset_password(reset_token, body.new_password)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    body: ChangePasswordRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.change_password(token, body.current_password, body.new_password)


@router.post("/verify-email/send", response_model=MessageResponse)
def send_verification_email(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.send_verification_email(token)


@router.post("/verify-email/confirm", response_model=MessageResponse)
def verify_email(
    body: VerifyEmailRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.verify_email(body.verification_code, token)


@router.post("/verify-email/resend", response_model=MessageResponse)
def resend_verification_email(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return auth_service.resend_verification_email(token)
