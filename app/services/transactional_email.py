"""Send transactional email via the log provider, Resend, or SMTP."""

import json
import logging
import smtplib
import sys
from email.message import EmailMessage
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import settings

logger = logging.getLogger(__name__)


async def send_email(to: str, subject: str, body_text: str) -> None:
    provider = (settings.email_provider or "log").strip().lower()
    if provider == "log":
        logger.info("Email to=%s subject=%s\n%s", to, subject, body_text)
        return
    if provider == "resend":
        await _send_resend(to, subject, body_text)
        return
    if provider == "smtp":
        _send_smtp(to, subject, body_text)
        return
    raise RuntimeError(f"Unsupported EMAIL_PROVIDER: {settings.email_provider}")


async def send_password_reset_email(to: str, reset_token: str) -> None:
    base = (settings.password_reset_url_base or "").strip()
    if base:
        link = f"{base.rstrip('/')}?token={reset_token}"
        body = (
            "Use the link below to reset your password. "
            f"It expires in {settings.reset_token_expire_minutes} minutes.\n\n"
            f"{link}\n"
        )
    else:
        body = (
            "A password reset was requested for your account. "
            "Open the app and enter the reset code from this email "
            f"(expires in {settings.reset_token_expire_minutes} minutes):\n\n"
            f"{reset_token}\n"
        )
    await send_email(to, "Reset your password", body)


async def send_otp_email(to: str, otp: str) -> None:
    body = (
        f"Your verification code is {otp}. "
        f"It expires in {settings.otp_expire_minutes} minutes."
    )
    await send_email(to, "Verify your email", body)


async def _send_resend(to: str, subject: str, body_text: str) -> None:
    api_key = (settings.resend_api_key or "").strip()
    if not api_key:
        raise RuntimeError("RESEND_API_KEY is required when EMAIL_PROVIDER=resend")
    payload = {
        "from": settings.email_from,
        "to": [to],
        "subject": subject,
        "text": body_text,
    }
    if sys.platform == "emscripten":
        await _send_resend_worker(api_key, payload)
        return
    request = Request(
        "https://api.resend.com/emails",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=30):
            pass
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Resend failed: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Resend request failed: {exc}") from exc


async def _send_resend_worker(api_key: str, payload: dict) -> None:
    from js import Object, fetch
    from pyodide.ffi import to_js

    options = to_js(
        {
            "method": "POST",
            "headers": {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            "body": json.dumps(payload),
        },
        dict_converter=Object.fromEntries,
    )
    response = await fetch("https://api.resend.com/emails", options)
    if int(response.status) >= 400:
        detail = await response.text()
        raise RuntimeError(f"Resend failed: {detail}")


def _send_smtp(to: str, subject: str, body_text: str) -> None:
    if sys.platform == "emscripten":
        raise RuntimeError(
            "SMTP is not available in Cloudflare Workers. Use EMAIL_PROVIDER=resend or log."
        )
    host = (settings.smtp_host or "").strip()
    if not host:
        raise RuntimeError("SMTP_HOST is required when EMAIL_PROVIDER=smtp")
    message = EmailMessage()
    message["From"] = settings.email_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body_text)
    with smtplib.SMTP(host, settings.smtp_port, timeout=30) as client:
        if settings.smtp_use_tls:
            client.starttls()
        if settings.smtp_user:
            client.login(settings.smtp_user, settings.smtp_password)
        client.send_message(message)
