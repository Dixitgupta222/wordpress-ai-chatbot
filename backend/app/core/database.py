"""SQLAlchemy engine and session management for PostgreSQL."""

from collections.abc import Generator

from fastapi import HTTPException
from sqlalchemy import URL, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=settings.database_user,
    password=settings.database_password,
    host=settings.database_host,
    port=settings.database_port,
    database=settings.database_name,
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and close it after the request."""
    database_session = SessionLocal()
    try:
        yield database_session
    except SQLAlchemyError:
        raise HTTPException(
            status_code=503,
            detail="The database is temporarily unavailable.",
        ) from None
    finally:
        database_session.close()
