from html import escape

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse

from app.schemas.users import (
    ForgotPasswordRequest,
    MeOut,
    RefreshRequest,
    ResendOtpRequest,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    VerifyEmailRequest,
)
from app.services.auth_service import AuthService, get_auth_service
from app.services.token_service import get_bearer_token
from app.services.validation_service import ValidationService, get_validation_service


router = APIRouter(prefix="/auth", tags=["Authentication API"])


@router.get("/check-username/{username}")
async def check_username(
    username: str,
    validation_service: ValidationService = Depends(get_validation_service),
):
    return await validation_service.check_username(username)


@router.get("/check-email/{email}")
async def check_email(
    email: str,
    validation_service: ValidationService = Depends(get_validation_service),
):
    return await validation_service.check_email(email)


@router.post("/register")
async def register(
    user_create: UserCreate,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.register_user(user_create)


def _verification_page(success: bool, message: str) -> str:
    title = "Email verified" if success else "Verification failed"
    color = "#4a148c" if success else "#b71c1c"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{title}</title>
</head>
<body style="font-family: sans-serif; background: #faf7fc; color: #333; margin: 0;">
  <main style="max-width: 480px; margin: 64px auto; padding: 32px; background: white; border-radius: 12px;">
    <h1 style="color: {color}; font-size: 24px;">{escape(title)}</h1>
    <p>{escape(message)}</p>
  </main>
</body>
</html>"""


@router.get("/verify-email", response_class=HTMLResponse)
async def verify_email_from_link(
    token: str,
    otp_code: str | None = None,
    code: str | None = None,
    auth_service: AuthService = Depends(get_auth_service),
):
    resolved_code = (otp_code or code or "").strip()
    if not resolved_code:
        return HTMLResponse(
            _verification_page(False, "This verification link is missing a code."),
            status_code=400,
        )
    try:
        await auth_service.verify_email(
            VerifyEmailRequest(token=token, otp_code=resolved_code)
        )
    except HTTPException as exc:
        detail = exc.detail if isinstance(exc.detail, str) else "Verification failed"
        return HTMLResponse(_verification_page(False, detail), status_code=exc.status_code)
    return HTMLResponse(
        _verification_page(True, "Your email is verified. You can close this page and sign in.")
    )


@router.post("/verify-email")
async def verify_email(
    request: VerifyEmailRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.verify_email(request)


@router.post("/login")
async def login(
    credentials: UserLogin,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.login(credentials.email, credentials.password)


@router.post("/resend-otp")
async def resend_otp(
    request: ResendOtpRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.resend_otp(request)


@router.post("/refresh")
async def refresh(
    request: RefreshRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.refresh(request.refresh_token)


@router.post("/logout")
async def logout(auth_service: AuthService = Depends(get_auth_service)):
    return await auth_service.logout()


@router.post("/forgot-password")
async def forgot_password(
    request: ForgotPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.forgot_password(request)


@router.post("/reset-password")
async def reset_password(
    request: ResetPasswordRequest,
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.reset_password(request)


@router.get("/me", response_model=MeOut)
async def me(
    token: str = Depends(get_bearer_token),
    auth_service: AuthService = Depends(get_auth_service),
):
    return await auth_service.me(token)
