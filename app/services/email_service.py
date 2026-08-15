import resend
from app.config import settings

resend.api_key = settings.RESEND_API_KEY

class EmailService:
    @staticmethod
    async def send_otp(email: str, otp_code: str, token: str):
        if not settings.RESEND_API_KEY:
            print(f"Skipping email send for {email} (no API key). OTP: {otp_code}")
            return
            
        verification_link = f"http://localhost:3000/verify?token={token}&code={otp_code}"
            
        html_content = f"""
        <div style="font-family: sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; color: #333;">
            <h2 style="color: #6a1b9a;">Welcome to Purple!</h2>
            <p>Hi there,</p>
            <p>Thanks for joining the early access waitlist. To complete your registration and secure your spot, please verify your email address.</p>
            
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
                Purple Habit Tracker
            </p>
        </div>
        """
            
        params: resend.Emails.SendParams = {
            "from": "Purple <onboarding@resend.dev>",
            "to": [email],
            "subject": "Verify your email - Purple",
            "html": html_content,
        }
        try:
            email_response = resend.Emails.send(params)
            print(email_response)
        except Exception as e:
            print(f"Failed to send email: {e}")
