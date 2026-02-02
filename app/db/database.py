import uuid
from datetime import datetime
from typing import Annotated, AsyncGenerator, Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import mapped_column, Mapped

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.settings import settings

# Engine and session configuration
async_engine = create_async_engine(settings.database_url)
AsyncSessionLocal = async_sessionmaker(
    class_=AsyncSession, autocommit=False, autoflush=False, bind=async_engine
)

# Type aliases
pk = Annotated[UUID, mapped_column(primary_key=True, default=uuid.uuid4)]
created_at = Annotated[
    datetime, mapped_column(server_default=text("TIMEZONE('utc', now())"))
]
updated_at = Annotated[
    datetime,
    mapped_column(
        server_default=text("TIMEZONE('utc', now())"),
        onupdate=datetime.utcnow,
    ),
]


class Base(DeclarativeBase):
    """
    Base class for all SQLAlchemy ORM models.

    Provides:
    - `id`: UUID primary key.
    - `created_at`: Timestamp when record was created (UTC).
    - `updated_at`: Timestamp when record was last updated (UTC).
    - `type_annotations_map`: Maps `str_256` to a SQLAlchemy string column of length 256.
    """

    id: Mapped[pk]
    created_at: Mapped[created_at]
    updated_at: Mapped[updated_at]


async def get_session() -> AsyncGenerator[AsyncSession | Any, Any]:
    """
    Yields an async database session and ensures proper cleanup after use.

    Yields:
        AsyncSession: An instance of SQLAlchemy async session.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
