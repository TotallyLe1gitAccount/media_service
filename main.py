from fastapi import FastAPI
from API.routes.videos import router as video_router
from auth.routes import router as auth_router
from database.core import engine
from database.models import Base
from handlers.exceptions import get_exception_handlers

Base.metadata.create_all(bind=engine)

app = FastAPI(
    exception_handlers=get_exception_handlers())

app.include_router(video_router)
app.include_router(auth_router)