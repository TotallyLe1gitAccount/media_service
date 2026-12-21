from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User


class UserCRUD:
    async def create_user(
        self, db: AsyncSession, username: str, email: str, password_hash: str
    ) -> User:
        user = User(username=username, email=email, password_hash=password_hash)
        db.add(user)
        await db.flush()
        await db.refresh(user)
        await db.commit()
        return user

    async def delete_user(self, db: AsyncSession, id: int) -> None:
        await db.execute(delete(User).where(User.id == id))
        await db.commit()

    async def edit_user(
        self,
        db: AsyncSession,
        id: int,
        new_username: str | None,
        new_email: str | None,
        new_password_hash: str | None,
    ) -> User | None:
        user = await db.get(User, id)
        if user is None:
            return None
        if new_username is not None:
            user.username = new_username
        if new_email is not None:
            user.email = new_email
        if new_password_hash is not None:
            user.password_hash = new_password_hash
        await db.commit()
        return user

    async def get_user_by_email(self, db: AsyncSession, email: str) -> User | None:
        return await db.scalar(select(User).where(User.email == email))

    async def get_user_by_username(
        self, db: AsyncSession, username: str
    ) -> User | None:
        return await db.scalar(select(User).where(User.username == username))

    async def get_users(self, db: AsyncSession, limit: int = 1000) -> Sequence[User]:
        return (await db.scalars(select(User).limit(limit))).all()
