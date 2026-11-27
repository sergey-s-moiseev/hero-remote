"""Необязательное хранилище PostgreSQL для одного процесса симуляции."""

from contextlib import contextmanager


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
        return self._connection.execute(sql.replace("?", "%s"), params)

    @contextmanager
    def transaction(self):
        with self._connection.transaction():
            yield self

    def close(self):
        self._connection.close()
