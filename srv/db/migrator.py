"""
Migrations live in app/db/migrations as modules with up(schema) and down(schema).
Files run in name order; each runs inside its own transaction since Postgres
DDL is transactional.
"""
import importlib.util
import logging
from datetime import datetime

from srv.config import APP
from srv.db import connection as db
from srv.db.schema import Schema

log = logging.getLogger("circus.migrate")

MIGRATIONS = APP / "db" / "migrations"
TABLE = "circus_migrations"
LOCK_ID = 7268700  # arbitrary, just has to be stable


def _ensure_table():
    db.execute(
        f'CREATE TABLE IF NOT EXISTS "{TABLE}" ('
        '"id" serial PRIMARY KEY, "name" text NOT NULL UNIQUE, "batch" integer NOT NULL, '
        '"ran_at" timestamptz NOT NULL DEFAULT now())'
    )


def files(path=None):
    path = path or MIGRATIONS
    if not path.exists():
        return []
    return sorted(p for p in path.glob("*.py") if not p.name.startswith("_"))


def _load(path):
    spec = importlib.util.spec_from_file_location(f"migration_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ran():
    _ensure_table()
    return {r["name"]: r["batch"] for r in db.select(f'SELECT name, batch FROM "{TABLE}" ORDER BY id')}


def status(path=None):
    done = ran()
    return [(p.stem, done.get(p.stem)) for p in files(path)]


def pending(path=None):
    done = ran()
    return [p.stem for p in files(path) if p.stem not in done]


def migrate(path=None, pretend=False, step=False):
    with db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(%s)", [LOCK_ID])
        done = ran()
        pending = [p for p in files(path) if p.stem not in done]
        batch = (max(done.values()) if done else 0) + 1
    out = []
    for p in pending:
        schema = Schema(dry=pretend)
        if pretend:
            _load(p).up(schema)
            out.append((p.stem, schema.log))
            continue
        with db.transaction():
            db.execute("SELECT pg_advisory_xact_lock(%s)", [LOCK_ID])
            # an index build can take longer than the app's statement timeout; waiting on a lock
            # can't, or every query on that table queues up behind the migration
            db.execute("SET LOCAL statement_timeout = 0")
            db.execute("SET LOCAL lock_timeout = '5s'")
            if db.scalar(f'SELECT 1 FROM "{TABLE}" WHERE name = %s', [p.stem]):
                continue
            _load(p).up(schema)
            db.execute(f'INSERT INTO "{TABLE}" (name, batch) VALUES (%s, %s)', [p.stem, batch])
        log.info("migrated %s", p.stem)
        out.append((p.stem, schema.log))
        if step:
            batch += 1
    return out


def rollback(path=None, steps=1):
    done = ran()
    if not done:
        return []
    batches = sorted(set(done.values()), reverse=True)[:steps]
    names = [n for n, b in reversed(list(done.items())) if b in batches]
    by_name = {p.stem: p for p in files(path)}
    out = []
    for name in names:
        p = by_name.get(name)
        with db.transaction():
            if p is not None:
                mod = _load(p)
                if hasattr(mod, "down"):
                    mod.down(Schema())
            db.execute(f'DELETE FROM "{TABLE}" WHERE name = %s', [name])
        log.info("rolled back %s", name)
        out.append(name)
    return out


def reset(path=None):
    return rollback(path, steps=10**6)


def wipe():
    """Drop everything in the public schema."""
    db.execute("DROP SCHEMA public CASCADE")
    db.execute("CREATE SCHEMA public")


def fresh(path=None):
    wipe()
    return migrate(path)


def stub_name(name):
    return f"{datetime.now():%Y_%m_%d_%H%M%S}_{name}"
