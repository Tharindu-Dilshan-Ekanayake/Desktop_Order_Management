from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor

from database.config import settings
from utils.logger import get_logger


logger = get_logger(__name__)


class DatabaseConnectionError(RuntimeError):
    pass


class Database:
    def __init__(self) -> None:
        self._pool: pool.SimpleConnectionPool | None = None

    def connect(self) -> None:
        if self._pool is not None:
            return
        try:
            self._pool = pool.SimpleConnectionPool(
                minconn=1,
                maxconn=8,
                cursor_factory=RealDictCursor,
                **settings.dsn,
            )
            logger.info("Connected to PostgreSQL database %s", settings.db_name)
        except psycopg2.Error as exc:
            logger.exception("Could not connect to PostgreSQL")
            raise DatabaseConnectionError(str(exc)) from exc

    def close(self) -> None:
        if self._pool is not None:
            self._pool.closeall()
            self._pool = None

    def _get_connection(self):
        self.connect()
        if self._pool is None:
            raise DatabaseConnectionError("Database pool is not initialized")
        return self._pool.getconn()

    def _release_connection(self, conn) -> None:
        if self._pool is not None:
            self._pool.putconn(conn)

    @contextmanager
    def cursor(self, commit: bool = False):
        conn = self._get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            yield cur
            if commit:
                conn.commit()
        except Exception:
            conn.rollback()
            logger.exception("Database operation failed")
            raise
        finally:
            cur.close()
            self._release_connection(conn)

    @contextmanager
    def transaction(self):
        conn = self._get_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)
        try:
            yield cur
            conn.commit()
        except Exception:
            conn.rollback()
            logger.exception("Database transaction failed")
            raise
        finally:
            cur.close()
            self._release_connection(conn)

    def fetch_one(self, query: str, params: tuple[Any, ...] | None = None) -> dict | None:
        with self.cursor() as cur:
            cur.execute(query, params)
            row = cur.fetchone()
            return dict(row) if row else None

    def fetch_all(self, query: str, params: tuple[Any, ...] | None = None) -> list[dict]:
        with self.cursor() as cur:
            cur.execute(query, params)
            return [dict(row) for row in cur.fetchall()]

    def execute(
        self,
        query: str,
        params: tuple[Any, ...] | None = None,
        fetch_one: bool = False,
        fetch_all: bool = False,
    ):
        with self.cursor(commit=True) as cur:
            cur.execute(query, params)
            if fetch_one:
                row = cur.fetchone()
                return dict(row) if row else None
            if fetch_all:
                return [dict(row) for row in cur.fetchall()]
            return cur.rowcount

    def run_sql_file(self, path: str | Path) -> None:
        sql_path = Path(path)
        with sql_path.open("r", encoding="utf-8") as file:
            script = file.read()
        with self.cursor(commit=True) as cur:
            cur.execute(script)
        logger.info("Executed SQL file: %s", sql_path)


database = Database()

