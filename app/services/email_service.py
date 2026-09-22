import logging
from urllib.parse import quote

import resend

from app.config import settings


logger = logging.getLogger(__name__)


def format_from_address(from_address: str, from_name: str | None = None) -> str:
    address = (from_address or "").strip()
    name = (from_name if from_name is not None else settings.email_from_name).strip()
    if not address:
        return address
    if "<" in address and ">" in address:
        return address
    if not name:
        return address
    return f"{name} <{address}>"


class EmailService:
    async def send_otp(self, email: str, otp_code: str, token: str):
        resend.api_key = settings.resend_api_key
        base_url = settings.app_base_url.rstrip("/")
        verification_link = f"{base_url}/verify?token={quote(token, safe='')}"
        html_content = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">
            <h2 style="color: #6a1b9a;">Welcome to habit tracker</h2>
            <p>Hi there,</p>
            <p>Thanks for joining habit tracker. To complete your registration and secure your spot, please verify your email address.</p>

            <div style="background-color: #f3e5f5; padding: 20px; text-align: center; border-radius: 8px; margin: 24px 0;">
                <p style="margin-top: 0; font-size: 14px; color: #666;">Your Verification Code</p>
                <h1 style="margin: 10px 0; font-size: 36px; letter-spacing: 8px; color: #4a148c;">{otp_code}</h1>
            </div>

            <p style="text-align: center;">
                <a href="{verification_link}" style="background-color: #7b1fa2; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; font-weight: bold; display: inline-block;">Verify Email Automatically</a>
            </p>

            <p style="margin-top: 30px; font-size: 14px; color: #666;">
                If you didn't request this email, you can safely ignore it.
            </p>
            <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;" />
            <p style="font-size: 12px; color: #999; text-align: center;">
habit tracker
            </p>
        </div>
        """
        params: resend.Emails.SendParams = {
            "from": format_from_address(settings.email_from_address, settings.email_from_name),
            "to": [email],
            "subject": "Verify your email - habit tracker",
            "html": html_content,
        }
        try:
            resend.Emails.send(params)
        except Exception:
            logger.exception("Failed to send verification email")

    async def send_password_reset(self, email: str, otp_code: str, token: str):
        resend.api_key = settings.resend_api_key
        base_url = settings.app_base_url.rstrip("/")
        reset_link = f"{base_url}/reset?token={quote(token, safe='')}"
        html_content = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #262626;">
            <h2 style="color: #262626;">Reset your password</h2>
            <p>Use this code to choose a new password for habit tracker.</p>
            <div style="background-color: #f0f0f0; padding: 20px; text-align: center; margin: 24px 0;">
                <p style="margin-top: 0; font-size: 14px; color: #6b6b6b;">Your reset code</p>
                <h1 style="margin: 10px 0; font-size: 36px; letter-spacing: 8px; color: #262626;">{otp_code}</h1>
            </div>
            <p style="text-align: center;">
                <a href="{reset_link}" style="background-color: #ff5e1f; color: white; padding: 12px 24px; text-decoration: none; font-weight: bold; display: inline-block;">Reset password</a>
            </p>
        </div>
        """
        params: resend.Emails.SendParams = {
            "from": format_from_address(settings.email_from_address, settings.email_from_name),
            "to": [email],
            "subject": "Reset your password - habit tracker",
            "html": html_content,
        }
        try:
            resend.Emails.send(params)
        except Exception:
            logger.exception("Failed to send password reset email")


def get_email_service() -> EmailService:
    return EmailService()
