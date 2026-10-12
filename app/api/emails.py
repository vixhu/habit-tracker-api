from fastapi import APIRouter
from app.services.email_service import EmailService
from app.services.email_service import get_email_service
from app.services.token_service import TokenService
from app.services.token_service import get_token_service
from fastapi import Depends

router = APIRouter( prefix="/email" ,tags = ["Emails API"])

@router.post("/send-otp")
def send_otp(
    token : TokenService = Depends(get_token_service), 
    email_service : EmailService = Depends(get_email_service)):

    return email_service.send_otp(token)


@router.post("/verify-otp")
def verify_otp(
    token : TokenService = Depends(get_token_service), 
    email_service : EmailService = Depends(get_email_service)):

    return email_service.verify_otp(token)



