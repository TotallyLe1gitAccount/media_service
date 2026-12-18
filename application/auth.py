from application.auth_ports import (
    AccessToken,
    AuthSecurity,
    UserAccount,
    UserRepository,
)
from exceptions.auth import InvalidUserOrPasswordError, UserAlreadyExistsError


class InvalidAccessTokenError(Exception):
    pass


class AuthenticatedUserNotFoundError(Exception):
    pass


class AuthService:
    def __init__(self, repo: UserRepository, security: AuthSecurity):
        self.repo = repo
        self.security = security

    async def register(self, username: str, email: str, password: str) -> UserAccount:
        user = await self.repo.get_user_by_username(username=username)
        if user:
            raise UserAlreadyExistsError()

        user = await self.repo.get_user_by_email(email=email)
        if user:
            raise UserAlreadyExistsError()

        hashed_password = await self.security.hash_password(password)
        return await self.repo.create_user(
            username=username,
            email=email,
            password_hash=hashed_password,
        )

    async def authenticate(self, email: str, password: str) -> UserAccount:
        user = await self.repo.get_user_by_email(email=email)
        if user is None:
            raise InvalidUserOrPasswordError()

        if not await self.security.verify_password(password, user.password_hash):
            raise InvalidUserOrPasswordError()

        return user

    async def login(self, email: str, password: str) -> AccessToken:
        user = await self.authenticate(email, password)
        token = self.security.generate_access_token({"sub": str(user.id)})
        return AccessToken(access_token=token)

    async def current_user(self, token: str) -> UserAccount:
        payload = self.security.decode_token(token)
        if payload is None:
            raise InvalidAccessTokenError()

        try:
            user_id = int(payload["sub"])
        except (ValueError, KeyError, TypeError):
            raise InvalidAccessTokenError() from None
        user = await self.repo.get_user(user_id)
        if user is None:
            raise AuthenticatedUserNotFoundError()
        return user
