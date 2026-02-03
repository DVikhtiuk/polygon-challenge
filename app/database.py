import uuid
from datetime import datetime
from typing import Annotated, AsyncGenerator
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import mapped_column, Mapped

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.settings import settings

# Engine and session configuration
async_engine = create_async_engine(settings.database_url, pool_pre_ping=True)
AsyncSessionLocal = async_sessionmaker(
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    bind=async_engine,
    expire_on_commit=False,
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


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Get async database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def close_db() -> None:
    """Close database connections gracefully."""
    await async_engine.dispose()
