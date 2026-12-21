from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse
from redis.exceptions import RedisError

from API.routes.videos import router as video_router
from auth.routes import router as auth_router
from config import get_settings
from database.core import engine
from handlers.exceptions import get_exception_handlers


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await engine.dispose()


app = FastAPI(lifespan=lifespan, exception_handlers=get_exception_handlers())

app.include_router(video_router)
app.include_router(auth_router)

if get_settings().mode == "DEV":
    from API.routes.debug import router as debug_router

    app.include_router(debug_router)


@app.get("/", include_in_schema=False)
async def home():
    return RedirectResponse("/docs")


@app.exception_handler(RedisError)
async def redis_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"code": "redis_unavailable"})
