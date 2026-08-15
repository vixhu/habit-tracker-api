from fastapi import Depends, HTTPException
from app.schemas.users import UserCreate
from app.services.user_service import UserService, get_user_service
from app.services.password_service import PasswordService, get_password_service
from app.services.validation_service import ValidationService, get_validation_service
from app.services.otp_service import OTPService, get_otp_service
from app.services.email_service import EmailService
from app.services.token_service import TokenService, get_token_service

class AuthService:
    def __init__(self, user_service: UserService, password_service: PasswordService, validation_service: ValidationService, otp_service: OTPService, token_service: TokenService):
        self.user_service = user_service
        self.password_service = password_service
        self.validation_service = validation_service
        self.otp_service = otp_service
        self.token_service = token_service

    async def register_user(self, user_create: UserCreate):
        user_create.username = user_create.username.strip().lower()
        user_create.email = user_create.email.strip().lower()

        await self.validation_service.check_if_email_exists(user_create.email)
        await self.validation_service.check_if_username_exists(user_create.username)

        # Hash the password if provided
        if user_create.password:
            hashed = self.password_service.hash_password(user_create.password)
            user_create.password = hashed
        else:
            user_create.password = ""

        new_user = await self.user_service.create_user(user_create)
        
        # Generate and store OTP
        otp_code = await self.otp_service.create_and_store_otp(new_user["id"])
        
        # Create temp token
        temp_token = self.token_service.create_temp_token(new_user["id"])
        
        # Send OTP via Resend
        await EmailService.send_otp(new_user["email"], otp_code, temp_token)

        return {
            "message": "User created successfully. Please verify your email.",
            "user": new_user,
            "token": temp_token
        }

        
    async def verify_email(self, token: str, otp_code: str):
        user_id = self.token_service.verify_temp_token(token)
        
        is_valid = await self.otp_service.verify_otp(user_id, otp_code)
        if not is_valid:
            raise HTTPException(status_code=400, detail="Invalid or expired OTP")
            
        await self.user_service.mark_email_as_verified(user_id)
        return {"message": "Email verified successfully"}

    async def login(self, username_or_email: str, password: str):
        # Allow login with email or username
        user = await self.user_service.get_user_by_email_or_username(username_or_email)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
            
        if not self.password_service.verify_password(password, user["hashed_password"]):
            raise HTTPException(status_code=401, detail="Invalid credentials")
            
        if not user.get("is_email_verified"):
            raise HTTPException(status_code=401, detail="Please verify your email first")
            
        access_token = self.token_service.create_access_token(user["id"])
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user["email"]
            }
        }

def get_auth_service(
    user_service: UserService = Depends(get_user_service),
    password_service: PasswordService = Depends(get_password_service),
    validation_service: ValidationService = Depends(get_validation_service),
    otp_service: OTPService = Depends(get_otp_service),
    token_service: TokenService = Depends(get_token_service)
) -> AuthService:
    return AuthService(user_service, password_service, validation_service, otp_service, token_service)
