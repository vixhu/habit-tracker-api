# from pydantic_settings import BaseSettings, SettingsConfigDict

# class Settings(BaseSettings):
#     database_url: str
#     access_secret: str
#     temp_secret: str
#     refresh_secret: str
#     #email_secret: str
#     algorithm: str
#     access_token_expire_minutes: int
#     refresh_token_expire_days: int
#     reset_token_expire_minutes: int
    

#     model_config = SettingsConfigDict(env_file=".env", extra="ignore")

# settings = Settings()