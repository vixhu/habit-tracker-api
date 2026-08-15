from typing import Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.schemas.users import UserCreate, LoginRequest
from app.services.auth_service import AuthService, get_auth_service
from app.services.validation_service import ValidationService, get_validation_service

router = APIRouter(prefix="/auth", tags=["Authentication API"])

class ValidationCheckResponse(BaseModel):
    available: bool
    message: Optional[str] = None

@router.get("/check-username/{username}", response_model=ValidationCheckResponse)
async def check_username(
    username: str,
    validation_service: ValidationService = Depends(get_validation_service)
):
    is_valid, err_msg = validation_service.validate_username_format(username)
    if not is_valid:
        return ValidationCheckResponse(available=False, message=err_msg)
        
    available = await validation_service.is_username_available(username)
    if not available:
        return ValidationCheckResponse(available=False, message="Username is already taken")
    return ValidationCheckResponse(available=True, message="Username is available")

@router.get("/check-email/{email}", response_model=ValidationCheckResponse)
async def check_email(
    email: str,
    validation_service: ValidationService = Depends(get_validation_service)
):
    if not validation_service.is_valid_email_format(email):
        return ValidationCheckResponse(available=False, message="Invalid email format")
        
    available = await validation_service.is_email_available(email)
    if not available:
        return ValidationCheckResponse(available=False, message="Email is already registered")
    return ValidationCheckResponse(available=True, message="Email is available")

@router.post("/register")
async def register(
    user_create: UserCreate, 
    auth_service: AuthService = Depends(get_auth_service)
):
    return await auth_service.register_user(user_create)

class VerifyEmailRequest(BaseModel):
    token: str
    otp_code: str

@router.post("/verify-email")
async def verify_email(
    request: VerifyEmailRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    return await auth_service.verify_email(request.token, request.otp_code)

@router.post("/login")`nasync def login(`n    request: LoginRequest,`n    auth_service: AuthService = Depends(get_auth_service)`n):`n    return await auth_service.login(request.email, request.password)

