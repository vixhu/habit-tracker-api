import os
import warnings
from functools import cached_property

_DEFAULT_SECRETS = frozenset(
    {"change-me-access", "change-me-refresh", "change-me-temp"},
)
_MIN_SECRET_LEN = 32


def _env(name: str, default: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return int(value)


class Settings:
    def __init__(self) -> None:
        self.cloudflare_d1_database_id = _env(
            "CLOUDFLARE_D1_DATABASE_ID",
            "f11b79a2-79f9-41de-b2d7-26c23c7f6a68",
        )
        self.cloudflare_d1_database_name = _env(
            "CLOUDFLARE_D1_DATABASE_NAME",
            "habit-tracker",
        )
        self.access_secret = _env("ACCESS_SECRET", "change-me-access")
        self.refresh_secret = _env("REFRESH_SECRET", "change-me-refresh")
        self.temp_secret = _env("TEMP_SECRET", "change-me-temp")
        self.algorithm = _env("ALGORITHM", "HS256")
        self.access_token_expire_minutes = _env_int("ACCESS_TOKEN_EXPIRE_MINUTES", 30)
        self.refresh_token_expire_days = _env_int("REFRESH_TOKEN_EXPIRE_DAYS", 7)
        self.reset_token_expire_minutes = _env_int("RESET_TOKEN_EXPIRE_MINUTES", 15)
        self.otp_expire_minutes = _env_int("OTP_EXPIRE_MINUTES", 10)
        self.debug_return_otp = _env_bool("DEBUG_RETURN_OTP", False)
        self.cors_origins = _env(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,"
            "http://localhost:5173,https://habits.vichu.workers.dev",
        )
        self.require_email_verification = _env_bool("REQUIRE_EMAIL_VERIFICATION", False)
        self.password_reset_url_base = _env("PASSWORD_RESET_URL_BASE", "")
        self.app_env = _env("APP_ENV", "development").strip().lower()
        self.email_provider = _env("EMAIL_PROVIDER", "log")
        self.email_from = _env("EMAIL_FROM", "noreply@example.com")
        self.resend_api_key = _env("RESEND_API_KEY", "")
        self.smtp_host = _env("SMTP_HOST", "")
        self.smtp_port = _env_int("SMTP_PORT", 587)
        self.smtp_user = _env("SMTP_USER", "")
        self.smtp_password = _env("SMTP_PASSWORD", "")
        self.smtp_use_tls = _env_bool("SMTP_USE_TLS", True)
        self.auth_rate_limit = _env("AUTH_RATE_LIMIT", "20/minute")

    @cached_property
    def is_production(self) -> bool:
        return self.app_env in {"production", "prod"}

    @cached_property
    def cors_origin_list(self) -> list[str]:
        raw = (self.cors_origins or "").strip()
        if raw == "*" or not raw:
            return ["*"]
        return [part.strip() for part in raw.split(",") if part.strip()]

    @cached_property
    def cors_allow_credentials(self) -> bool:
        return "*" not in self.cors_origin_list

    def collect_runtime_errors(self) -> list[str]:
        errors: list[str] = []
        if self.is_production:
            if self.debug_return_otp:
                errors.append("DEBUG_RETURN_OTP must be false in production")
            for name, value in (
                ("ACCESS_SECRET", self.access_secret),
                ("REFRESH_SECRET", self.refresh_secret),
                ("TEMP_SECRET", self.temp_secret),
            ):
                if value in _DEFAULT_SECRETS or len(value) < _MIN_SECRET_LEN:
                    errors.append(
                        f"{name} must be a random value of at least "
                        f"{_MIN_SECRET_LEN} characters in production"
                    )
            return errors

        if any(
            secret in _DEFAULT_SECRETS
            for secret in (self.access_secret, self.refresh_secret, self.temp_secret)
        ):
            warnings.warn(
                "JWT secrets are still defaults; set ACCESS_SECRET, "
                "REFRESH_SECRET, and TEMP_SECRET before deploying.",
                stacklevel=2,
            )
        return []

    @cached_property
    def runtime_config_errors(self) -> list[str]:
        return self.collect_runtime_errors()

    @cached_property
    def is_runtime_configured(self) -> bool:
        return not self.runtime_config_errors


settings = Settings()
