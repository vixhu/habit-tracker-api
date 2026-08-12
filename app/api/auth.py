from fastapi import APIRouter, Depends
from app.schemas.users import UserCreate
from app.services.auth_service import AuthService, get_auth_service

router = APIRouter(prefix="/auth", tags=["Authentication API"])

@router.post("/register")
async def register(
    user_create: UserCreate, 
    auth_service: AuthService = Depends(get_auth_service)
):
    return await auth_service.register_user(user_create)
