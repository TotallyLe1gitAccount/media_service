from typing import Annotated

from fastapi import APIRouter, Depends

from application.auth import AuthService
from application.auth_ports import UserAccount
from auth.dependencies import get_auth_service, get_current_user
from auth.schemas import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    Token,
    UserResponse,
)

router = APIRouter(prefix="/auth")


@router.post("/register", response_model=RegisterResponse)
async def register(
    service: Annotated[AuthService, Depends(get_auth_service)], form_data: RegisterRequest
):
    user = await service.register(form_data.username, form_data.email, form_data.password)
    return {"id": user.id, "username": user.username, "email": user.email}


@router.post("/login", response_model=Token)
async def login(
    service: Annotated[AuthService, Depends(get_auth_service)], form_data: LoginRequest
):
    token = await service.login(form_data.email, form_data.password)
    return Token(access_token=token.access_token, token_type=token.token_type)


@router.get("/me", response_model=UserResponse)
def get_me(user: Annotated[UserAccount, Depends(get_current_user)]):
    return user
