from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    access_secret: str
    temp_secret: str
    refresh_secret: str
    algorithm: str
    access_token_expire_minutes: int
    refresh_token_expire_days: int
    reset_token_expire_minutes: int
    d1_database_id: str
    cloudflare_account_id: str
    cloudflare_api_token: str
    resend_api_key: str
    email_from_address: str = "habits@vichu.xyz"
    email_from_name: str = "habit tracker"
    api_base_url: str = Field(
        default="https://habits-api.vichu.xyz",
        validation_alias=AliasChoices("NEXT_PUBLIC_API_URL", "API_BASE_URL"),
    )
    app_base_url: str = "https://habits.vichu.xyz"
    docs_enabled: bool = True
    cors_origins: str | None = None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
