from fastapi import Depends
from app.schemas.users import UserCreate
from app.services.user_service import UserService, get_user_service
from app.services.password_service import PasswordService, get_password_service
from app.services.validation_service import ValidationService, get_validation_service

class AuthService:
    def __init__(self, user_service: UserService, password_service: PasswordService, validation_service: ValidationService):
        self.user_service = user_service
        self.password_service = password_service
        self.validation_service = validation_service

    async def register_user(self, user_create: UserCreate):
        user_create.username = user_create.username.strip().lower()
        user_create.email = user_create.email.strip().lower()

        await self.validation_service.check_if_email_exists(user_create.email)
        await self.validation_service.check_if_username_exists(user_create.username)

        # Hash the password if provided, otherwise use a placeholder for waitlist
        # if user_create.password:
        #     # hashed = self.password_service.hash_password(user_create.password)
        #     user_create.password = hashed
        # else:
        #     user_create.password = ""

        new_user = await self.user_service.create_user(user_create)

        return {
            "message": "User created successfully",
            "user": new_user
        }

def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    password_service: PasswordService = Depends(get_password_service),
    validation_service: ValidationService = Depends(get_validation_service)
) -> AuthService:
    return AuthService(user_service, password_service, validation_service)
