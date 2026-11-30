from fastapi import FastAPI

from API.routes.debug import router as debug_router
from API.routes.videos import router as video_router
from auth.routes import router as auth_router
from config import settings
from handlers.exceptions import get_exception_handlers

app = FastAPI(
    exception_handlers=get_exception_handlers())

app.include_router(video_router)
app.include_router(auth_router)