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


def get(key, default=None):
    value = _local.get(key)
    if value is not _MISS:
        return value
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
        _local.put(key, row["value"], _local_ttl(row["ttl"]))
    return row["value"]


def put(key, value, ttl=None):
    ttl = _seconds(ttl)
    if _driver() == "memory":
        _local.put(key, value, ttl)
        return value
    encoded = _json(value)
    # keep the local copy identical to what a db read would give back
    value = json.loads(encoded)
    db.execute(
        "INSERT INTO cache (key, value, expires_at) VALUES (%s, %s::jsonb, "
        "CASE WHEN %s::int IS NULL THEN NULL ELSE now() + make_interval(secs => %s::int) END) "
        "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, expires_at = EXCLUDED.expires_at",
        [key, encoded, ttl, ttl],
    )
    _local.put(key, value, _local_ttl(ttl))
    return value


def _json(value):
    from srv.http.response import dumps
    return dumps(value)


def has(key):
    return get(key, _MISS) is not _MISS


def remember(key, ttl, fn):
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
