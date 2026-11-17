"""
Postgres connection handling.

One pool per process. Inside `transaction()` every query on the current
thread/task reuses the same connection, so models and raw queries compose.
"""
import atexit
import contextvars
import logging
import threading
import time
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from srv.config import config, env

log = logging.getLogger("circus.db")

_pool = None
_current = contextvars.ContextVar("circus_db_conn", default=None)
_listeners = []


def dsn():
    url = config("database.url") or env("DATABASE_URL")
    if url:
        return url
    return psycopg.conninfo.make_conninfo(
        host=config("database.host", "localhost"),
        port=config("database.port", 5432),
        dbname=config("database.database", "circus"),
        user=config("database.username", "circus"),
        password=config("database.password", ""),
        application_name=config("database.application_name", "circus"),
    )


def _configure(conn):
    conn.prepare_threshold = config("database.prepare_threshold", 5)
    timeout = config("database.statement_timeout")
    if timeout:
        conn.execute(f"SET statement_timeout = {int(timeout)}")
        conn.commit()


_pool_lock = threading.Lock()


def pool():
    global _pool
    if _pool is None:
        with _pool_lock:  # two first requests at once mustn't build two pools
            if _pool is None:
                _pool = ConnectionPool(
                    dsn(),
                    min_size=config("database.pool_min", 1),
                    max_size=config("database.pool_max", 10),
                    kwargs={"row_factory": dict_row, "autocommit": True},
                    configure=_configure,
                    # after a postgres restart, a dead connection is noticed here instead of failing a request
                    check=ConnectionPool.check_connection,
                    open=True,
                    name="circus",
                )
                atexit.register(close)
    return _pool


def close():
    global _pool
    if _pool is not None:
        _pool.close()
        _pool = None


def on_query(fn):
    """Register fn(sql, params, ms) to be called after every query."""
    _listeners.append(fn)
    return fn


@contextmanager
def connection():
    conn = _current.get()
    if conn is not None:
        yield conn
        return
    with pool().connection() as conn:
        yield conn


@contextmanager
def transaction():
    """Nested calls become savepoints."""
    conn = _current.get()
    if conn is not None:
        with conn.transaction():
            yield conn
        return

    with pool().connection() as conn:
        token = _current.set(conn)
        try:
            with conn.transaction():
                yield conn
        finally:
            _current.reset(token)


def _adapt(params):
    if params is None:
        return None
    return [Jsonb(p) if isinstance(p, (dict, list)) and not _is_array(p) else p for p in params]


def _is_array(value):
    # lists of scalars go through as postgres arrays, lists of dicts as jsonb
    return isinstance(value, list) and all(not isinstance(v, (dict, list)) for v in value)


def _run(sql, params, fetch):
    start = time.perf_counter()
    with connection() as conn:
        cur = conn.execute(sql, _adapt(params))
        result = fetch(cur)
    ms = (time.perf_counter() - start) * 1000
    for fn in _listeners:
        fn(sql, params, ms)
    if ms > config("database.slow_query_ms", 500):
        log.warning("slow query (%.0fms): %s", ms, sql if len(sql) < 300 else sql[:300] + "...")
    return result


def select(sql, params=None):
    return _run(sql, params, lambda cur: cur.fetchall())


def select_one(sql, params=None):
    return _run(sql, params, lambda cur: cur.fetchone())


def scalar(sql, params=None):
    row = _run(sql, params, lambda cur: cur.fetchone())
    if row is None:
        return None
    return next(iter(row.values()))


def execute(sql, params=None):
    """Returns affected row count."""
    return _run(sql, params, lambda cur: cur.rowcount)


def execute_many(sql, rows):
    start = time.perf_counter()
    with connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(sql, [_adapt(r) for r in rows])
            count = cur.rowcount
    ms = (time.perf_counter() - start) * 1000
    for fn in _listeners:
        fn(sql, None, ms)
    return count


def copy_rows(table, columns, rows):
    """Bulk load with COPY. Much faster than inserts for imports."""
    cols = ", ".join(quote(c) for c in columns)
    count = 0
    with connection() as conn:
        with conn.cursor() as cur:
            with cur.copy(f"COPY {quote(table)} ({cols}) FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
                    count += 1
    return count


def quote(name):
    if name == "*":
        return name
    parts = name.split(".")
    return ".".join(p if p == "*" else '"' + p.replace('"', '""') + '"' for p in parts)
