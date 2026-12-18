from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from domain.video import VideoStatus as VideoStatus


class Base(DeclarativeBase):
    pass


class Video(Base):
    __tablename__ = "videos"

    id: Mapped[int] = mapped_column(primary_key=True)
    filename: Mapped[str] = mapped_column(String(50), nullable=False)
    raw_key: Mapped[str] = mapped_column(String(255), nullable=False)
    processed_key: Mapped[str | None] = mapped_column(String(255), nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    thumbnail_key: Mapped[str | None] = mapped_column(String(255), nullable=True)

    status: Mapped[VideoStatus] = mapped_column(
        Enum(
            VideoStatus, values_callable=lambda enum: [member.value for member in enum]
        ),
        default=VideoStatus.UPLOADED,
        nullable=False,
    )

    owner = relationship("User", back_populates="videos")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    videos = relationship("Video", back_populates="owner")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class ObjectCleanup(Base):
    __tablename__ = "object_cleanup"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    attempts: Mapped[int] = mapped_column(server_default="0")
