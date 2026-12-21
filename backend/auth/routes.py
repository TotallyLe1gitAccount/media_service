import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from redis.asyncio import Redis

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
from auth.security import decode_token
from auth.sessions import check_origin, digest, get_sessions, issue, session_key

Sessions = Annotated[Redis, Depends(get_sessions)]

router = APIRouter(prefix="/auth", dependencies=[Depends(check_origin)])


@router.post("/register", response_model=RegisterResponse)
async def register(
    service: Annotated[AuthService, Depends(get_auth_service)],
    form_data: RegisterRequest,
):
    user = await service.register(
        form_data.username, form_data.email, form_data.password
    )
    return {"id": user.id, "username": user.username, "email": user.email}


@router.post("/login", response_model=Token)
async def login(
    service: Annotated[AuthService, Depends(get_auth_service)],
    form_data: LoginRequest,
    response: Response,
    sessions: Sessions,
):
    user = await service.authenticate(form_data.email, form_data.password)
    return await issue(response, sessions, user.id)


@router.post("/refresh", response_model=Token)
async def refresh(
    request: Request,
    response: Response,
    sessions: Sessions,
    service: Annotated[AuthService, Depends(get_auth_service)],
):
    token = request.cookies.get("refresh_token", "")
    sid, sep, secret = token.partition(".")
    value = await sessions.get(session_key(sid)) if sep else None
    if not value:
        raise HTTPException(401, "invalid refresh token")
    uid, hashed = value.decode().split(":", 1)
    if not secrets.compare_digest(
        hashed, digest(secret)
    ) or not await service.repo.get_user(int(uid)):
        raise HTTPException(401, "invalid refresh token")
    return await issue(response, sessions, int(uid), token)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response, sessions: Sessions):
    token = request.cookies.get("refresh_token", "")
    sid, sep, secret = token.partition(".")
    if sep:
        key = session_key(sid)
        value = await sessions.get(key)
        if value and secrets.compare_digest(
            value.decode().split(":", 1)[1], digest(secret)
        ):
            await sessions.delete(key)
    bearer = request.headers.get("authorization", "")
    access = (
        bearer[7:]
        if bearer.lower().startswith("bearer ")
        else request.cookies.get("access_token", "")
    )
    payload = decode_token(access)
    if payload and payload.get("sid"):
        await sessions.delete(session_key(payload["sid"]))
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token", path="/auth")


@router.get("/me", response_model=UserResponse)
def get_me(user: Annotated[UserAccount, Depends(get_current_user)]):
    return user
