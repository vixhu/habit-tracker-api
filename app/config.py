from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    ACCESS_SECRET: str
    TEMP_SECRET: str
    REFRESH_SECRET: str 
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int 
    REFRESH_TOKEN_EXPIRE_DAYS: int 
    RESET_TOKEN_EXPIRE_MINUTES: int 
    D1_DATABASE_ID: str 
    CLOUDFLARE_ACCOUNT_ID: str 
    CLOUDFLARE_API_TOKEN: str 
    RESEND_API_KEY: str 

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()