from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    database_url : str
    database_url_local : str | None = None
    secret_key : str
    mode : str
    redis_url: str = "redis://127.0.0.1:6379/0"

    #login
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    #storage
    s3_endpoint_url : str
    s3_access_key : str
    s3_secret_key : str
    s3_bucket_name : str
    s3_region : str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


settings = AppSettings()

