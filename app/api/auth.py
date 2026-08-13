from fastapi import APIRouter, Depends
from pydantic import BaseModel
from app.schemas.users import UserCreate
from app.services.auth_service import AuthService, get_auth_service
from app.services.validation_service import ValidationService, get_validation_service

router = APIRouter(prefix="/auth", tags=["Authentication API"])

class UsernameCheckResponse(BaseModel):
    available: bool

@router.get("/check-username/{username}", response_model=UsernameCheckResponse)
async def check_username(
    username: str,
    validation_service: ValidationService = Depends(get_validation_service)
):
    available = await validation_service.is_username_available(username)
    return UsernameCheckResponse(available=available)

@router.post("/register")
async def register(
    user_create: UserCreate, 
    auth_service: AuthService = Depends(get_auth_service)
):
    return await auth_service.register_user(user_create)
