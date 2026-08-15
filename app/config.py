from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    access_secret: str = "your-access-secret"
    temp_secret: str = "your-temp-secret"
    refresh_secret: str = "your-refresh-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    reset_token_expire_minutes: int = 15
    D1_DATABASE_ID: str = ""
    CLOUDFLARE_ACCOUNT_ID: str = ""
    CLOUDFLARE_API_TOKEN: str = ""
    RESEND_API_KEY: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()