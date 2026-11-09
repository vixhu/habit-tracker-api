import os
import warnings
from functools import cached_property

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEFAULT_SECRETS = frozenset(
    {"change-me-access", "change-me-refresh", "change-me-temp"},
)
_MIN_SECRET_LEN = 32


def _settings_model_config() -> SettingsConfigDict:
    env_file = None if os.getenv("VERCEL") else ".env"
    return SettingsConfigDict(
        env_file=env_file,
        env_file_encoding="utf-8",
        extra="ignore",
    )


class Settings(BaseSettings):
    database_url: str = "sqlite:///./habit_tracker.db"
    cloudflare_d1_database_id: str = "a8d25c23-b702-4313-a18f-f99dc2e5daf7"
    cloudflare_d1_database_name: str = "habit-tracker"
    d1_bridge_url: str = ""
    d1_bridge_secret: str = ""
    access_secret: str = "change-me-access"
    refresh_secret: str = "change-me-refresh"
    temp_secret: str = "change-me-temp"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    reset_token_expire_minutes: int = 15
    otp_expire_minutes: int = 10
    debug_return_otp: bool = False
    cors_origins: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "https://habits.vichu.workers.dev"
    )
    require_email_verification: bool = False
    password_reset_url_base: str = ""
    bootstrap_tables: bool = True
    app_env: str = "development"

    email_provider: str = "log"
    email_from: str = "noreply@example.com"
    resend_api_key: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True

    auth_rate_limit: str = "20/minute"

    model_config = _settings_model_config()

    @field_validator("app_env", mode="before")
    @classmethod
    def normalize_app_env(cls, value: object) -> str:
        if value is None:
            return "development"
        return str(value).strip().lower()

    @cached_property
    def is_production(self) -> bool:
        if self.app_env in {"production", "prod"}:
            return True
        return bool(os.getenv("VERCEL"))

    @cached_property
    def cors_origin_list(self) -> list[str]:
        raw = (self.cors_origins or "").strip()
        if raw == "*" or not raw:
            return ["*"]
        return [part.strip() for part in raw.split(",") if part.strip()]

    @cached_property
    def cors_allow_credentials(self) -> bool:
        return "*" not in self.cors_origin_list

    @cached_property
    def should_bootstrap_tables(self) -> bool:
        # Bridge-backed databases are managed by D1/Alembic migrations. Creating
        # tables during import makes the whole app (including /health) depend on
        # the bridge being reachable and can race with deployment migrations.
        if os.getenv("VERCEL") or (self.d1_bridge_url or "").strip():
            return False
        return self.bootstrap_tables

    def collect_runtime_errors(self) -> list[str]:
        errors: list[str] = []
        if self.is_production:
            missing_bridge = not (
                (self.d1_bridge_url or "").strip()
                and (self.d1_bridge_secret or "").strip()
            )
            if missing_bridge:
                errors.append(
                    "Production requires D1_BRIDGE_URL and D1_BRIDGE_SECRET"
                )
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
            s in _DEFAULT_SECRETS
            for s in (self.access_secret, self.refresh_secret, self.temp_secret)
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
