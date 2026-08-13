import pytest
from unittest.mock import Mock
from auth.service import AuthService
from exceptions.auth import UserAlreadyExistsError, InvalidUserOrPasswordError
from auth.schemas import RegisterRequest, LoginRequest, Token
from auth.security import generate_access_token, hash_password
import asyncio

@pytest.fixture
def service():
    return AuthService(
        db=Mock(),
        repo=Mock()
    )

@pytest.mark.asyncio
async def test_register_creates_user(service):
    service.repo.get_user_by_username.return_value = None
    service.repo.get_user_by_email.return_value = None

    service.repo.create_user.return_value = Mock(
        id=1,
        username="foo",
        email="foo@example.com"
    )

    data = RegisterRequest(
        username="foo",
        email="foo@example.com",
        password="secret123"
    )

    result = await service.register(data)

    assert result == {
        "id": 1,
        "username": "foo",
        "email": "foo@example.com"
    }

    service.repo.get_user_by_username.assert_called_once_with(
        db=service.db,
        username="foo"
    ) 

    service.repo.get_user_by_email.assert_called_once_with(
        db=service.db,
        email="foo@example.com"
    )

    service.repo.create_user.assert_called_once()

@pytest.mark.asyncio
async def test_register_existing_username_raises_error(service):
    service.repo.get_user_by_username.return_value = "foo"

    data = RegisterRequest(
        username="foo",
        email="foo@example.com",
        password="secret123"
    )

    with pytest.raises(UserAlreadyExistsError):
        await service.register(data)

    service.repo.get_user_by_email.assert_not_called()
    service.repo.create_user.assert_not_called()

@pytest.mark.asyncio
async def test_register_existing_email_raises_error(service):
    service.repo.get_user_by_username.return_value = None
    service.repo.get_user_by_email.return_value = "foo@example.com"

    data = RegisterRequest(
        username="foo",
        email="foo@example.com",
        password="secret123"
    )

    with pytest.raises(UserAlreadyExistsError):
        await service.register(data)

    service.repo.create_user.assert_not_called()

@pytest.mark.asyncio
async def test_login_returns_token(service):
    service.repo.get_user_by_email.return_value = Mock(
        id=1,
        email="foo@example.com",
        username="foo",
        password_hash=hash_password("test123")
    )

    data = LoginRequest(
        email="foo@example.com",
        password="test123"
    )

    res = await service.login(data)
    assert res == Token(
        access_token=generate_access_token({"sub": "1"}),
        token_type="bearer"
    )

    service.repo.get_user_by_email.assert_called_once_with(
        db=service.db,
        email="foo@example.com"
    )

@pytest.mark.asyncio
async def test_login_invalid_user_raises_error(service):
    service.repo.get_user_by_email.return_value = None

    data = LoginRequest(
        email="foo@example.com",
        password="test123"
    )

    with pytest.raises(InvalidUserOrPasswordError):
        await service.login(data)

@pytest.mark.asyncio
async def test_login_invalid_password_raises_erorr(service):
    service.repo.get_user_by_email.return_value = Mock(        
        id=1,
        email="foo@example.com",
        username="foo",
        password_hash=hash_password("test123")
    )

    data = LoginRequest(
        email="foo@example.com",
        password="invalid123"
    )

    with pytest.raises(InvalidUserOrPasswordError):
        await service.login(data)


    