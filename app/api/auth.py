from fastapi import APIRouter, Depends, Request

from app.rate_limit import limiter
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    LogoutAllRequest,
    PasswordResetRequest,
    RefreshRequest,
    ResetPasswordRequest,
    TokenPairResponse,
    VerifyEmailRequest,
)
from app.schemas.availability import AvailabilityResponse
from app.schemas.sessions import SessionListResponse
from app.schemas.users import MessageResponse, PrivateUserResponse, UserCreate
from app.services.auth_service import AuthService, get_auth_service
from app.services.token_service import get_bearer_token
from config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/me", response_model=PrivateUserResponse)
async def get_me(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.get_current_user(token)


@router.get("/check-username", response_model=AvailabilityResponse)
@limiter.limit(settings.auth_rate_limit)
async def check_username(
    request: Request,
    username: str,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.check_username_available(username)


@router.get("/check-email", response_model=AvailabilityResponse)
@limiter.limit(settings.auth_rate_limit)
async def check_email(
    request: Request,
    email: str,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.check_email_available(email)


@router.get("/sessions", response_model=SessionListResponse)
async def list_sessions(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.list_sessions(token)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
async def revoke_session(
    session_id: int,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.revoke_session(session_id, token)


@router.post("/register", response_model=MessageResponse, status_code=201)
@limiter.limit(settings.auth_rate_limit)
async def register(
    request: Request,
    user_create: UserCreate,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.register_user(user_create)


@router.post("/login", response_model=TokenPairResponse)
@limiter.limit(settings.auth_rate_limit)
async def login(
    request: Request,
    body: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.login_user(body.username, body.password)


@router.post("/refresh", response_model=TokenPairResponse)
@limiter.limit(settings.auth_rate_limit)
async def refresh(
    request: Request,
    body: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.refresh_token(body.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.logout_user(token)


@router.post("/logout-all", response_model=MessageResponse)
async def logout_all(
    body: LogoutAllRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.logout_all_devices(body.refresh_token)


@router.post("/password-reset/request", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def request_password_reset(
    request: Request,
    body: PasswordResetRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.request_password_reset(body.email)


@router.post("/password-reset/verify", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def verify_password_reset(
    request: Request,
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.verify_reset_token(reset_token)


@router.post("/password-reset/confirm", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def confirm_password_reset(
    request: Request,
    body: ResetPasswordRequest,
    reset_token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.reset_password(reset_token, body.new_password)


@router.post("/password/change", response_model=MessageResponse)
async def change_password(
    body: ChangePasswordRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.change_password(
        token, body.current_password, body.new_password
    )


@router.post("/email-verification/send", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def send_verification_email(
    request: Request,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.send_verification_email(token)


@router.post("/email-verification/confirm", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def verify_email(
    request: Request,
    body: VerifyEmailRequest,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.verify_email(body.verification_code, token)


@router.post("/email-verification/resend", response_model=MessageResponse)
@limiter.limit(settings.auth_rate_limit)
async def resend_verification_email(
    request: Request,
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.resend_verification_email(token)
