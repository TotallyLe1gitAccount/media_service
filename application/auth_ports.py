from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class UserAccount:
    id: int
    username: str
    email: str
    password_hash: str
    created_at: datetime


@dataclass(frozen=True, slots=True)
class AccessToken:
    access_token: str
    token_type: str = "bearer"


class UserRepository(Protocol):
    async def get_user(self, user_id: int) -> UserAccount | None: ...
    async def get_user_by_username(self, username: str) -> UserAccount | None: ...
    async def get_user_by_email(self, email: str) -> UserAccount | None: ...

    async def create_user(
        self, *, username: str, email: str, password_hash: str
    ) -> UserAccount: ...


class AuthSecurity(Protocol):
    async def hash_password(self, password: str) -> str: ...
    async def verify_password(self, password: str, password_hash: str) -> bool: ...
    def generate_access_token(self, token_data: dict) -> str: ...
    def decode_token(self, token: str) -> dict | None: ...
