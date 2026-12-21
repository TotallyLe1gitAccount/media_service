from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession

from application.auth_ports import UserAccount
from application.video_ports import VideoDetails, VideoForProcessing
from database.models import User, Video
from database.repositories.user import UserCRUD
from database.repositories.video import VideoCRUD
from domain.video import VideoStatus


def _video_details(video: Video) -> VideoDetails:
    return VideoDetails(
        id=video.id,
        filename=video.filename,
        processed_key=video.processed_key,
        created_at=video.created_at,
        status=video.status,
        thumbnail_key=video.thumbnail_key,
    )


def _user_account(user: User) -> UserAccount:
    return UserAccount(
        id=user.id,
        username=user.username,
        email=user.email,
        password_hash=user.password_hash,
        created_at=user.created_at,
    )


class SqlAlchemyVideoRepository:
    def __init__(self, db: AsyncSession, crud: VideoCRUD):
        self.db = db
        self.crud = crud

    async def create_video(
        self, *, filename: str, raw_key: str, owner_id: int, status: VideoStatus
    ) -> int:
        video = await self.crud.create_video(
            db=self.db,
            filename=filename,
            raw_key=raw_key,
            processed_key=None,
            thumbnail_key=None,
            owner_id=owner_id,
            status=status,
        )
        return video.id

    async def update_status(
        self, video_id: int, old_status: VideoStatus, new_status: VideoStatus
    ) -> bool:
        return await self.crud.update_status(self.db, video_id, old_status, new_status)

    async def update_processed_video(
        self, video_id: int, processed_key: str, thumbnail_key: str
    ) -> bool:
        return await self.crud.update_processed_video(
            self.db, video_id, processed_key, thumbnail_key
        )

    async def get_video_for_processing(
        self, video_id: int
    ) -> VideoForProcessing | None:
        # End the read transaction before the worker calls S3 or FFmpeg.
        async with self.db.begin():
            video = await self.db.get(Video, video_id, populate_existing=True)
            if video is None:
                return None
            return VideoForProcessing(raw_key=video.raw_key, status=video.status)

    async def refresh_video(self, video_id: int) -> VideoDetails:
        video = await self.db.get(Video, video_id, populate_existing=True)
        if video is None:
            raise InvalidRequestError(f"Could not refresh video {video_id}")
        return _video_details(video)

    async def rollback(self) -> None:
        await self.db.rollback()
        connection = self.db.bind
        if isinstance(connection, AsyncConnection) and connection.invalidated:
            # Reconnecting would let a worker write without its advisory lock.
            raise InvalidRequestError("The session's database connection was lost")

    async def get_video(self, video_id: int) -> VideoDetails | None:
        video = await self.crud.get_video(self.db, video_id)
        return _video_details(video) if video is not None else None

    async def get_videos(self) -> list[VideoDetails]:
        return [_video_details(video) for video in await self.crud.get_videos(self.db)]

    async def get_owned_video(self, video_id: int, owner_id: int) -> VideoDetails | None:
        video = await self.crud.get_owned_video(self.db, video_id, owner_id)
        return _video_details(video) if video is not None else None

    async def get_owned_videos(self, owner_id: int) -> list[VideoDetails]:
        videos = await self.crud.get_owned_videos(self.db, owner_id)
        return [_video_details(video) for video in videos]

    async def get_video_for_deletion(self, video_id: int) -> Video | None:
        return await self.crud.get_video(self.db, video_id)

    async def delete_video(self, video_id: int) -> None:
        await self.crud.delete_video(self.db, video_id)


class SqlAlchemyUserRepository:
    def __init__(self, db: AsyncSession, crud: UserCRUD):
        self.db = db
        self.crud = crud

    async def get_user(self, user_id: int) -> UserAccount | None:
        user = await self.db.get(User, user_id)
        return _user_account(user) if user is not None else None

    async def get_user_by_username(self, username: str) -> UserAccount | None:
        user = await self.crud.get_user_by_username(self.db, username)
        return _user_account(user) if user is not None else None

    async def get_user_by_email(self, email: str) -> UserAccount | None:
        user = await self.crud.get_user_by_email(self.db, email)
        return _user_account(user) if user is not None else None

    async def create_user(
        self, *, username: str, email: str, password_hash: str
    ) -> UserAccount:
        user = await self.crud.create_user(
            db=self.db, username=username, email=email, password_hash=password_hash
        )
        return _user_account(user)
