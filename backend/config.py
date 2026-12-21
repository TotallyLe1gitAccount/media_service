from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import (
    Field,
    FiniteFloat,
    HttpUrl,
    PositiveInt,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError

NonEmptySecret = Annotated[SecretStr, Field(min_length=1)]
HmacAlgorithm = Literal["HS256", "HS384", "HS512"]
MIN_JWT_KEY_BYTES = {"HS256": 32, "HS384": 48, "HS512": 64}


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    database_url: NonEmptySecret
    db_pool_size: PositiveInt = 5
    db_max_overflow: Annotated[int, Field(ge=0)] = 10
    db_pool_timeout: Annotated[FiniteFloat, Field(gt=0)] = 30.0

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
        except (ArgumentError, ValueError):
            raise ValueError("DATABASE_URL must be a PostgreSQL DSN") from None

        if (
            url.drivername
            not in {
                "postgres",
                "postgresql",
                "postgresql+asyncpg",
                "postgresql+psycopg",
                "postgresql+psycopg2",
            }
            or not url.database
        ):
            raise ValueError("DATABASE_URL must name a PostgreSQL database")

        url = url.set(drivername="postgresql+asyncpg")
        sslmode = url.query.get("sslmode")
        if sslmode is not None:
            if "ssl" in url.query or not isinstance(sslmode, str):
                raise ValueError("DATABASE_URL must specify only one SSL mode")
            url = url.difference_update_query(["sslmode"]).update_query_dict(
                {"ssl": sslmode}
            )
        return SecretStr(url.render_as_string(hide_password=False))

    @property
    def sqlalchemy_url(self) -> URL:
        return make_url(self.database_url.get_secret_value())


class AppSettings(DatabaseSettings):
    mode: Literal["DEV", "TEST", "PROD"] = "PROD"
    secret_key: NonEmptySecret
    algorithm: HmacAlgorithm = "HS256"
    access_token_expire_minutes: PositiveInt = 30
    refresh_token_expire_days: PositiveInt = 30

    redis_url: NonEmptySecret
    redis_socket_timeout: PositiveInt
    celery_broker_url: str
    celery_result_backend: str
    celery_queue: str = Field(min_length=1)
    celery_prefetch: PositiveInt
    celery_result_expires: PositiveInt
    celery_cleanup_interval: PositiveInt
    celery_max_retries: PositiveInt
    celery_retry_delay: PositiveInt
    celery_acks_late: bool
    celery_reject_on_worker_lost: bool
    celery_retry_on_startup: bool
    celery_retry_backoff: bool

    s3_endpoint_url: HttpUrl
    s3_playback_endpoint_url: HttpUrl | None = None
    s3_access_key: NonEmptySecret
    s3_secret_key: NonEmptySecret
    s3_bucket_name: Annotated[str, Field(min_length=1, pattern=r"^\S+$")]
    s3_region: Annotated[str, Field(min_length=1, pattern=r"^\S+$")]

    @field_validator("mode", mode="before")
    @classmethod
    def normalize_mode(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @field_validator("redis_url")
    @classmethod
    def validate_redis_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = urlsplit(value.get_secret_value())
            valid = (url.scheme == "unix" and bool(url.path)) or (
                url.scheme in {"redis", "rediss"}
                and bool(url.hostname)
                and url.port != 0
            )
        except ValueError:
            valid = False
        if not valid:
            raise ValueError(
                "REDIS_URL must be a valid redis://, rediss:// or unix:// URL"
            )
        return value

    @model_validator(mode="after")
    def validate_jwt_key(self) -> Self:
        minimum = MIN_JWT_KEY_BYTES[self.algorithm]
        if (
            self.mode == "PROD"
            and len(self.secret_key.get_secret_value().encode()) < minimum
        ):
            raise ValueError(
                f"SECRET_KEY must be at least {minimum} bytes for {self.algorithm}"
            )
        return self


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()
