"""Database session and engine management."""

import functools
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
    """Enable foreign-key enforcement on SQLite connections.

    SQLite ships with FK enforcement OFF by default, which would silently break
    ``ON DELETE CASCADE`` and referential integrity. This is a no-op on other
    backends because the listener is only attached to SQLite engines.
    """
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()


@functools.lru_cache
def get_engine() -> Engine:
    """Create and cache the database engine.

    Handles SQLite-specific check_same_thread and foreign-key enforcement.

    Returns:
        SQLAlchemy Engine instance.
    """
    settings = get_settings()
    url = settings.database_url

    if url.startswith("sqlite"):
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            echo=False,
        )
        event.listen(engine, "connect", _enable_sqlite_foreign_keys)
        return engine
    return create_engine(url, pool_pre_ping=True, echo=False)


def get_session_local() -> sessionmaker[Session]:
    """Create a session factory bound to the *current* configured engine.

    Resolved lazily on every call so that configuration changes (e.g. tests
    pointing at a temporary database) are always honored.

    Returns:
        SQLAlchemy sessionmaker configured for the database.
    """
    engine = get_engine()
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def SessionLocal() -> Session:
    """Create a new session bound to the current engine.

    Named ``SessionLocal`` for the conventional call-site ergonomics
    (``db = SessionLocal()``) used by background tasks and services. Unlike a
    frozen module-level ``sessionmaker``, this resolves the engine on each call,
    so a background task always talks to the configured database rather than the
    one that happened to exist at import time.

    Returns:
        A new SQLAlchemy Session.
    """
    return get_session_local()()


def get_db() -> Generator[Session, None, None]:
    """Dependency to get a database session.

    Yields:
        SQLAlchemy Session instance.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
