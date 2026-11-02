from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    access_secret: str = "change-me-access"
    refresh_secret: str = "change-me-refresh"
    temp_secret: str = "change-me-temp"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    reset_token_expire_minutes: int = 15
    otp_expire_minutes: int = 10
    debug_return_otp: bool = False

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
