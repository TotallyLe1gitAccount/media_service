from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import settings

engine = create_engine(settings.database_url)

Sessionlocal = sessionmaker(
    bind=engine,
    expire_on_commit=False,
    )

def get_db() -> Generator[Session, None, None]:
    with Sessionlocal() as db:
        yield db

