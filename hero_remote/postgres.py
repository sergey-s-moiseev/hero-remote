"""Необязательное хранилище PostgreSQL для одного процесса симуляции."""

from contextlib import contextmanager
from os import environ
from pathlib import Path


def configured_dsn():
    dsn = environ.get("HERO_REMOTE_POSTGRES_DSN")
    host = environ.get("HERO_REMOTE_POSTGRES_HOST")
    if dsn or not host:
        return dsn
    from psycopg.conninfo import make_conninfo

    password = Path(environ["HERO_REMOTE_POSTGRES_PASSWORD_FILE"]).read_text(encoding="utf-8").strip()
    return make_conninfo(host=host, dbname="hero_remote", user="hero_remote", password=password)


# Advisory lock scope is the database. One server owns all in-memory tab leases.
_SERVER_LOCK = 0x4865726F52656D


class PostgresStorage:
    def __init__(self, dsn):
        try:
            import psycopg
        except ImportError:
            raise RuntimeError("Установите зависимости из requirements-postgres.txt") from None
        try:
            self._connection = psycopg.connect(dsn, autocommit=True, connect_timeout=3)
        except psycopg.Error:
            raise RuntimeError("Не удалось подключиться к PostgreSQL") from None
        try:
            acquired, = self.execute("SELECT pg_try_advisory_lock(?)", (_SERVER_LOCK,)).fetchone()
            if not acquired:
                raise RuntimeError("Симуляция для этой базы PostgreSQL уже запущена")
        except BaseException:
            self.close()
            raise

    def execute(self, sql, params=()):
        return self._connection.execute(_psycopg_placeholders(sql), params)

    @contextmanager
    def transaction(self):
        with self._connection.transaction():
            yield self

    def close(self):
        self._connection.close()


def _psycopg_placeholders(sql):
    """Заменяет '?' на '%s' вне строковых литералов ('...', экранирование '')."""
    result = []
    index = 0
    in_string = False
    while index < len(sql):
        char = sql[index]
        if in_string:
            result.append(char)
            if char == "'":
                if index + 1 < len(sql) and sql[index + 1] == "'":
                    result.append("'")
                    index += 1
                else:
                    in_string = False
        elif char == "'":
            in_string = True
            result.append(char)
        elif char == "?":
            result.append("%s")
        else:
            result.append(char)
        index += 1
    return "".join(result)
