import secrets
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db import Base


def _utcnow():
    return datetime.now(timezone.utc)


class Podcast(Base):
    __tablename__ = "podcast"

    id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False, default="My Podcast")
    description = Column(Text, default="")
    author = Column(Text, default="")
    artwork_url = Column(Text, default="")
    language = Column(Text, default="en")
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)


class Episode(Base):
    __tablename__ = "episode"

    id = Column(Integer, primary_key=True)
    title = Column(Text, nullable=False)
    description = Column(Text, default="")
    gdrive_url = Column(Text, nullable=False)
    gdrive_file_id = Column(Text, nullable=False)
    file_size_bytes = Column(Integer, default=0)
    duration_seconds = Column(Integer, default=0)
    mime_type = Column(Text, default="audio/mpeg")
    episode_number = Column(Integer)
    published_at = Column(DateTime)
    created_at = Column(DateTime, default=_utcnow)
    is_published = Column(Boolean, default=False)

    downloads = relationship("Download", back_populates="episode", cascade="all, delete-orphan")


class Subscriber(Base):
    __tablename__ = "subscriber"

    id = Column(Integer, primary_key=True)
    username = Column(Text, nullable=False, unique=True)
    slack_user_id = Column(Text)
    token = Column(Text, nullable=False, unique=True, default=lambda: secrets.token_urlsafe(12))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    last_feed_access = Column(DateTime)

    downloads = relationship("Download", back_populates="subscriber", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_subscriber_token", "token"),
        Index("ix_subscriber_username", "username"),
    )


class Download(Base):
    __tablename__ = "download"

    id = Column(Integer, primary_key=True)
    subscriber_id = Column(Integer, ForeignKey("subscriber.id"), nullable=False)
    episode_id = Column(Integer, ForeignKey("episode.id"), nullable=False)
    downloaded_at = Column(DateTime, default=_utcnow)
    user_agent = Column(Text, default="")
    ip_address = Column(Text, default="")

    subscriber = relationship("Subscriber", back_populates="downloads")
    episode = relationship("Episode", back_populates="downloads")

    __table_args__ = (
        Index("ix_download_subscriber_id", "subscriber_id"),
        Index("ix_download_episode_id", "episode_id"),
        Index("ix_download_downloaded_at", "downloaded_at"),
    )
