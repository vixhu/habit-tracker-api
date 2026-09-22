from fastapi import APIRouter, Depends

from app.schemas.users import UserCreate, UserLogin, VerifyEmailRequest
from app.services.auth_service import AuthService, get_auth_service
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
