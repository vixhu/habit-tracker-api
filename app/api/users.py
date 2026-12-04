from fastapi import APIRouter, Depends

from app.schemas.user import (
    EmailUpdateRequest,
    MessageResponse,
    UserPrivate,
    UserUpdate,
)
from app.services.email_verification_service import (
    EmailVerificationService,
    get_email_verification_service,
)
from app.services.token_service import get_bearer_token
from app.services.user_service import UserService, get_user_service

router = APIRouter(prefix="/users", tags=["Users API"])


@router.get("/me", response_model=UserPrivate)
def get_me(
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return user_service.get_me(token)


@router.get("/me/export")
def export_my_data(
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return user_service.export_user_data(token)


@router.get("/{username}", response_model=UserPrivate)
def get_profile(
    username: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return user_service.get_profile(username, token)


@router.put("/{username}", response_model=MessageResponse)
def update_profile(
    username: str,
    user_update: UserUpdate,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    user_service.assert_path_username(username, token)
    return user_service.update_profile(user_update, token)


@router.put("/{username}/email", response_model=MessageResponse)
def update_email(
    username: str,
    body: EmailUpdateRequest,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
    email_verification_service: EmailVerificationService = Depends(
        get_email_verification_service
    ),
):
    user_service.assert_path_username(username, token)
    result = user_service.update_email(body.email, token)
    if result.get("requires_verification"):
        otp_result = email_verification_service.send_otp(token)
        response = MessageResponse(
            status=result["status"],
            message=result["message"],
            requires_verification=True,
        )
        if "otp" in otp_result:
            response.otp = otp_result["otp"]
        return response
    return MessageResponse(**result)


@router.put("/{username}/avatar", response_model=MessageResponse)
def update_avatar(
    username: str,
    avatar_url: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    user_service.assert_path_username(username, token)
    return user_service.update_avatar(avatar_url, token)


@router.put("/{username}/timezone", response_model=MessageResponse)
def update_timezone(
    username: str,
    timezone: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    user_service.assert_path_username(username, token)
    return user_service.update_timezone(timezone, token)


@router.delete("/{username}/delete", response_model=MessageResponse)
def delete_account(
    username: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    user = user_service.get_user_from_token(token)
    user_service.assert_path_username(username, token)
    return user_service.delete_account(user.id, token)
