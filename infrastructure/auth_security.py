import datetime

import jwt
from pwdlib import PasswordHash

from config import get_settings
from infrastructure.threading import run_blocking


def generate_access_token(token_data: dict) -> str:
    settings = get_settings()
    to_encode = token_data.copy()
    expired = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(
        minutes=settings.access_token_expire_minutes
    )
    to_encode.update({"exp": expired})
    return jwt.encode(
        to_encode, settings.secret_key.get_secret_value(), settings.algorithm
    )


def decode_token(token: str) -> dict | None:
    settings = get_settings()
    try:
        return jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError:
        return None


password_hash = PasswordHash.recommended()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return password_hash.hash(password)


class AuthSecurityAdapter:
    async def hash_password(self, password: str) -> str:
        return await run_blocking(hash_password, password)

    async def verify_password(self, password: str, password_hash: str) -> bool:
        return await run_blocking(verify_password, password, password_hash)

    generate_access_token = staticmethod(generate_access_token)
    decode_token = staticmethod(decode_token)
