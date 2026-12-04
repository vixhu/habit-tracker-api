from fastapi import APIRouter, Depends

from app.schemas.users import (
    AvatarUpdateRequest,
    EmailUpdateRequest,
    MessageResponse,
    PrivateUserResponse,
    TimezoneUpdateRequest,
    UserDataExportResponse,
    UserUpdate,
)
from app.services.email_service import EmailService, get_email_service
from app.services.token_service import get_bearer_token
from app.services.user_service import UserService, get_user_service

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=PrivateUserResponse)
async def get_me(
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return await user_service.get_me(token)


@router.get("/me/export", response_model=UserDataExportResponse)
async def export_my_data(
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return await user_service.export_user_data(token)


@router.get("/{username}", response_model=PrivateUserResponse)
async def get_profile(
    username: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    return await user_service.get_profile(username, token)


@router.patch("/{username}", response_model=MessageResponse)
async def update_profile(
    username: str,
    user_update: UserUpdate,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    await user_service.assert_path_username(username, token)
    return await user_service.update_profile(user_update, token)


@router.patch("/{username}/email", response_model=MessageResponse)
async def update_email(
    username: str,
    body: EmailUpdateRequest,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
    email_service: EmailService = Depends(get_email_service),
):
    await user_service.assert_path_username(username, token)
    result = await user_service.update_email(body.email, token)
    if result.get("requires_verification"):
        otp_result = await email_service.send_otp(token)
        response = MessageResponse(
            status=result["status"],
            message=result["message"],
            requires_verification=True,
        )
        if "otp" in otp_result:
            response.otp = otp_result["otp"]
        return response
    return MessageResponse(**result)


@router.patch("/{username}/avatar", response_model=MessageResponse)
async def update_avatar(
    username: str,
    body: AvatarUpdateRequest,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    await user_service.assert_path_username(username, token)
    return await user_service.update_avatar(body.avatar_url, token)


@router.patch("/{username}/timezone", response_model=MessageResponse)
async def update_timezone(
    username: str,
    body: TimezoneUpdateRequest,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    await user_service.assert_path_username(username, token)
    return await user_service.update_timezone(body.timezone, token)


@router.delete("/{username}", response_model=MessageResponse)
async def delete_account(
    username: str,
    token: str = Depends(get_bearer_token),
    user_service: UserService = Depends(get_user_service),
):
    user = await user_service.get_user_from_token(token)
    await user_service.assert_path_username(username, token)
    return await user_service.delete_account(user.id, token)
