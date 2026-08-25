from fastapi import APIRouter, Depends
from auth.dependencies import get_auth_service, get_current_user
from auth.service import AuthService
from auth.schemas import (
    RegisterRequest, RegisterResponse,
    LoginRequest, Token, UserResponse
)
from typing import Annotated

router = APIRouter(prefix="/auth")

@router.post("/register", response_model=RegisterResponse)
async def register(service: Annotated[AuthService, Depends(get_auth_service)], form_data: RegisterRequest):
    user = await service.register(form_data)
    return user
    

@router.post("/login", response_model=Token)
async def login(service: Annotated[AuthService, Depends(get_auth_service)], form_data: LoginRequest):
    return await service.login(form_data)


@router.get("/me", response_model=UserResponse)
def get_me(
    user = Depends(get_current_user)
):
    return user
    
