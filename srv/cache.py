"""
Cache on an UNLOGGED postgres table (skips the WAL, so writes are cheap) with
a small in-process layer in front for hot keys.

    stats = cache.remember("stats:home", 300, compute_stats)
"""
import json
import threading
import time
from collections import OrderedDict
from datetime import timedelta

from srv.config import config
from srv.db import connection as db

_MISS = object()


class _Local:
    def __init__(self, size=1024):
        self.size = size
        self.data = OrderedDict()
        self.lock = threading.Lock()

    def get(self, key):
        with self.lock:
            item = self.data.get(key)
            if item is None:
                return _MISS
            value, expires = item
            if expires and expires < time.time():
                del self.data[key]
                return _MISS
            self.data.move_to_end(key)
            return value

    def put(self, key, value, ttl):
        with self.lock:
            self.data[key] = (value, time.time() + ttl if ttl else None)
            self.data.move_to_end(key)
            while len(self.data) > self.size:
                self.data.popitem(last=False)

    def forget(self, key):
        with self.lock:
            self.data.pop(key, None)

    def clear(self):
        with self.lock:
            self.data.clear()


_local = _Local()


def _seconds(ttl):
    if isinstance(ttl, timedelta):
        return int(ttl.total_seconds())
    return int(ttl) if ttl else None


def _driver():
    return config("cache.driver", "database")


def _local_ttl(ttl):
    cap = config("cache.local_ttl", 10)
    return min(ttl, cap) if ttl else cap


# the local layer keeps encoded json and decodes on every hit: callers each get their own copy,
# so one thread changing a cached dict can't change it for everyone else
def get(key, default=None):
    encoded = _local.get(key)
    if encoded is not _MISS:
        return json.loads(encoded)
    if _driver() == "memory":
        return default
    row = db.select_one(
        "SELECT value, extract(epoch FROM expires_at - now())::int AS ttl FROM cache "
        "WHERE key = %s AND (expires_at IS NULL OR expires_at > now())",
        [key],
    )
    if row is None:
        return default
    if row["ttl"] is None or row["ttl"] > 0:
        _local.put(key, _json(row["value"]), _local_ttl(row["ttl"]))
    return row["value"]


def put(key, value, ttl=None):
    ttl = _seconds(ttl)
    encoded = _json(value)
    if _driver() == "memory":
        _local.put(key, encoded, ttl)
        return json.loads(encoded)
    # what the caller gets back is the same as a later read would give
    db.execute(
        "INSERT INTO cache (key, value, expires_at) VALUES (%s, %s::jsonb, "
        "CASE WHEN %s::int IS NULL THEN NULL ELSE now() + make_interval(secs => %s::int) END) "
        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, expires_at = EXCLUDED.expires_at",
        [key, encoded, ttl, ttl],
    )
    _local.put(key, encoded, _local_ttl(ttl))
    return json.loads(encoded)


def _json(value):
    from srv.http.response import dumps
    return dumps(value)


def has(key):
    return get(key, _MISS) is not _MISS


_locks = {}
_locks_guard = threading.Lock()


def remember(key, ttl, fn):
    value = get(key, _MISS)
    if value is not _MISS:
        return value
    # one thread computes a missing value; the rest wait for it instead of all doing the work
    with _locks_guard:
        lock = _locks.setdefault(key, threading.Lock())
        if len(_locks) > 4096:
            _locks.clear()
            _locks[key] = lock
    with lock:
        value = get(key, _MISS)
        if value is _MISS:
            value = put(key, fn(), ttl)
    return value


def forget(key):
    _local.forget(key)
    if _driver() != "memory":
        db.execute("DELETE FROM cache WHERE key = %s", [key])


def forget_prefix(prefix):
    _local.clear()
    if _driver() != "memory":
        escaped = prefix.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        db.execute("DELETE FROM cache WHERE key LIKE %s", [escaped + "%"])


def flush():
    _local.clear()
    if _driver() != "memory":
        db.execute("TRUNCATE cache")


def gc():
    if _driver() == "memory":
        return 0
    return db.execute("DELETE FROM cache WHERE expires_at < now()")
