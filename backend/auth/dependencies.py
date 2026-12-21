from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from application.auth import (
    AuthenticatedUserNotFoundError,
    AuthService,
    InvalidAccessTokenError,
)
from application.auth_ports import UserAccount
from auth.security import decode_token
from auth.sessions import check_origin, get_sessions, session_key
from database.adapters import SqlAlchemyUserRepository
from database.core import get_db
from database.repositories.user import UserCRUD
from infrastructure.auth_security import AuthSecurityAdapter

oauth2_scheme = HTTPBearer(auto_error=False)


def get_auth_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    repository: Annotated[UserCRUD, Depends(UserCRUD)],
) -> AuthService:
    return AuthService(SqlAlchemyUserRepository(db, repository), AuthSecurityAdapter())


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(oauth2_scheme)],
    sessions: Annotated[Redis, Depends(get_sessions)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserAccount:
    if "authorization" in request.headers:
        token = credentials.credentials if credentials else ""
    else:
        check_origin(request)
        token = request.cookies.get("access_token", "")
    try:
        payload = decode_token(token)
        if (
            not payload
            or not payload.get("sid")
            or not await sessions.exists(session_key(payload["sid"]))
        ):
            raise InvalidAccessTokenError()
        return await service.current_user(token)
    except InvalidAccessTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token"
        ) from None
    except AuthenticatedUserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found"
        ) from None
