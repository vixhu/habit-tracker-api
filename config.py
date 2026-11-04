from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Override on Vercel with DATABASE_URL (Postgres or sqlite:////tmp/...).
    database_url: str = "sqlite:///./habit_tracker.db"
    cloudflare_d1_database_id: str = "a8d25c23-b702-4313-a18f-f99dc2e5daf7"
    cloudflare_d1_database_name: str = "habit-tracker"
    # Persistent database. When both are set, SQLAlchemy talks to D1 through the bridge worker.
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

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
