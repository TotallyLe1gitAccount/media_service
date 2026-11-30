from datetime import datetime, timezone
from unittest.mock import AsyncMock, Mock

import pytest

from application.auth import AuthService
from application.auth_ports import UserAccount, UserRepository
from auth.security import decode_token, hash_password
from exceptions.auth import InvalidUserOrPasswordError, UserAlreadyExistsError
from infrastructure.auth_security import AuthSecurityAdapter


@pytest.fixture
def service():
    return AuthService(repo=AsyncMock(spec=UserRepository), security=AuthSecurityAdapter())


@pytest.mark.asyncio
async def test_register_creates_user(service):
    service.repo.get_user_by_username.return_value = None
    service.repo.get_user_by_email.return_value = None
    service.repo.create_user.return_value = UserAccount(
        id=1,
        username="foo",
        email="foo@example.com",
        password_hash="test-hash",
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
    )

    result = await service.register("foo", "foo@example.com", "secret123")

    assert (result.id, result.username, result.email) == (1, "foo", "foo@example.com")
    service.repo.get_user_by_username.assert_awaited_once_with(username="foo")
    service.repo.get_user_by_email.assert_awaited_once_with(email="foo@example.com")
    service.repo.create_user.assert_awaited_once()


@pytest.mark.asyncio
async def test_register_existing_username_raises_error(service):
    service.repo.get_user_by_username.return_value = "foo"

    with pytest.raises(UserAlreadyExistsError):
        await service.register("foo", "foo@example.com", "secret123")

    service.repo.get_user_by_email.assert_not_awaited()
    service.repo.create_user.assert_not_awaited()


@pytest.mark.asyncio
async def test_register_existing_email_raises_error(service):
    service.repo.get_user_by_username.return_value = None
    service.repo.get_user_by_email.return_value = "foo@example.com"

    with pytest.raises(UserAlreadyExistsError):
        await service.register("foo", "foo@example.com", "secret123")

    service.repo.create_user.assert_not_awaited()


@pytest.mark.asyncio
async def test_login_returns_token(service):
    service.repo.get_user_by_email.return_value = Mock(
        id=1,
        email="foo@example.com",
        username="foo",
        password_hash=hash_password("test123"),
    )

    result = await service.login("foo@example.com", "test123")

    assert result.token_type == "bearer"
    assert decode_token(result.access_token)["sub"] == "1"
    service.repo.get_user_by_email.assert_awaited_once_with(email="foo@example.com")


@pytest.mark.asyncio
async def test_login_invalid_user_raises_error(service):
    service.repo.get_user_by_email.return_value = None

    with pytest.raises(InvalidUserOrPasswordError):
        await service.login("foo@example.com", "test123")


@pytest.mark.asyncio
async def test_login_invalid_password_raises_erorr(service):
    service.repo.get_user_by_email.return_value = Mock(
        id=1,
        email="foo@example.com",
        username="foo",
        password_hash=hash_password("test123"),
    )

    with pytest.raises(InvalidUserOrPasswordError):
        await service.login("foo@example.com", "invalid123")
