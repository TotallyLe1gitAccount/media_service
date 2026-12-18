import hashlib
import secrets
from collections.abc import AsyncIterator

from fastapi import HTTPException, Request, Response
from redis.asyncio import Redis

from config import get_settings
from infrastructure.auth_security import generate_access_token

# Compare and replace atomically, so two refreshes cannot use the same secret.
ROTATE = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
redis.call('SET', KEYS[1], ARGV[2], 'EX', ARGV[3])
return 1
"""


async def get_sessions() -> AsyncIterator[Redis]:
    async with Redis.from_url(
        get_settings().redis_url.get_secret_value(),
        socket_connect_timeout=get_settings().redis_socket_timeout,
        socket_timeout=get_settings().redis_socket_timeout,
    ) as client:
        yield client


def session_key(sid: str) -> str:
    return f"media:session:{sid}"


def digest(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def check_origin(request: Request):
    origin = request.headers.get("origin")
    if (origin and origin != str(request.base_url).rstrip("/")) or request.headers.get(
        "sec-fetch-site"
    ) in {"cross-site", "same-site"}:
        raise HTTPException(403, "cross-origin request")


async def issue(
    response: Response, sessions: Redis, uid: int, previous: str | None = None
):
    settings = get_settings()
    ttl = settings.refresh_token_expire_days * 86400
    secret = secrets.token_urlsafe(48)
    if previous is None:
        sid = secrets.token_hex(24)
        await sessions.set(session_key(sid), f"{uid}:{digest(secret)}", ex=ttl)
    else:
        sid, old = previous.split(".", 1)
        if not await sessions.eval(
            ROTATE,
            1,
            session_key(sid),
            f"{uid}:{digest(old)}",
            f"{uid}:{digest(secret)}",
            ttl,
        ):
            raise HTTPException(401, "invalid refresh token")
    access = generate_access_token(
        {"sub": str(uid), "sid": sid, "jti": secrets.token_hex(16)}
    )
    secure = settings.mode == "PROD"
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        "access_token",
        access,
        max_age=settings.access_token_expire_minutes * 60,
        httponly=True,
        secure=secure,
        samesite="strict",
    )
    response.set_cookie(
        "refresh_token",
        f"{sid}.{secret}",
        path="/auth",
        max_age=ttl,
        httponly=True,
        secure=secure,
        samesite="strict",
    )
    return {"access_token": access, "token_type": "bearer"}
