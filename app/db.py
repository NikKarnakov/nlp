import os
from threading import Lock

from fastapi import HTTPException
from psycopg import OperationalError
from psycopg_pool import ConnectionPool, PoolTimeout

_pool = None
_lock = Lock()


def get_pool():
    global _pool
    with _lock:
        if _pool is None:
            url = os.getenv("DATABASE_URL")
            if not url:
                raise HTTPException(503, "Не задан DATABASE_URL")
            _pool = ConnectionPool(
                url,
                min_size=1,
                max_size=10,
                timeout=4,
                open=True,
                kwargs={
                    "options": "-c statement_timeout=5000 -c default_transaction_read_only=on"
                },
            )
        return _pool


def close_pool():
    global _pool
    with _lock:
        if _pool:
            _pool.close()
            _pool = None


def db_conn():
    try:
        with get_pool().connection() as conn:
            yield conn
    except (PoolTimeout, OperationalError):
        raise HTTPException(503, "База данных недоступна") from None
