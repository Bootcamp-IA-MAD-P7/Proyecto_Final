"""Engine of PostgreSQL and the readiness check of the database."""

from __future__ import annotations

import logging
from typing import Any

import psycopg
from psycopg.errors import _WaitTimeout
from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.exc import DBAPIError, InterfaceError, OperationalError, SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

logger = logging.getLogger(__name__)

CONNECT_TIMEOUT_SECONDS = 3


def make_engine(database_url: str, answer_timeout: float | None = None) -> Engine:
    """Engine whose connections wait answer_timeout seconds for each answer, or without a limit."""
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
    )
    if answer_timeout is not None:
        connection_class = _limited_connection(answer_timeout)

        @event.listens_for(engine, "do_connect")
        def connect(_dialect: Any, _record: Any, args: list[Any], options: dict[str, Any]) -> Any:
            return connection_class.connect(*args, **options)

    return engine


def _limited_connection(answer_timeout: float) -> type[psycopg.Connection]:
    """Connection that fails if the database takes longer than answer_timeout to answer.

    The limit is here because nobody else sees a database that hangs: statement_timeout needs the
    server to answer, and TCP keepalives succeed while its operating system is alive.
    """

    class LimitedConnection(psycopg.Connection):
        def wait(self, gen: Any, interval: float = 0.1, timeout: float | None = None) -> Any:
            if timeout is not None:
                return super().wait(gen, interval, timeout)
            try:
                return super().wait(gen, interval, answer_timeout)
            except _WaitTimeout as error:
                # Closed, so a late answer never reaches the next user of the connection.
                self.pgconn.finish()
                raise psycopg.OperationalError("the database did not answer in time") from error

    return LimitedConnection


def is_database_unavailable(error: BaseException) -> bool:
    """The database is down or cannot attend now, so the same operation may work later.

    OperationalError covers what does not depend on the query: refused or lost connections,
    restarts, locks and exhausted resources.
    """
    if isinstance(error, (OperationalError, InterfaceError, PoolTimeoutError)):
        return True
    return isinstance(error, DBAPIError) and error.connection_invalidated


def database_available(engine: Engine | None) -> bool:
    if engine is None:
        return False
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError as error:
        # Only the type: the message can carry the host, the user or the connection string.
        logger.warning("database not available: %s", type(error).__name__)
        return False
