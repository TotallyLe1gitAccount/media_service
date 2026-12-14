from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from application.auth import (
    AuthenticatedUserNotFoundError,
    AuthService,
    InvalidAccessTokenError,
)
from application.auth_ports import UserAccount
from database.adapters import SqlAlchemyUserRepository
from database.core import get_db
from database.repositories.user import UserCRUD
from infrastructure.auth_security import AuthSecurityAdapter

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def get_auth_service(
    db: Annotated[AsyncSession, Depends(get_db)],
    repository: Annotated[UserCRUD, Depends(UserCRUD)],
) -> AuthService:
    return AuthService(SqlAlchemyUserRepository(db, repository), AuthSecurityAdapter())


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    service: Annotated[AuthService, Depends(get_auth_service)],
) -> UserAccount:
    try:
        return await service.current_user(token)
    except InvalidAccessTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token"
        ) from None
    except AuthenticatedUserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found"
        ) from None
