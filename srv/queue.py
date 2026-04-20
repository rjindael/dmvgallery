"""
Background jobs backed by Postgres. No redis needed.

    @job(queue="default", retries=3, backoff=30)
    def send_welcome(user_id): ...

    send_welcome.dispatch(user.id)
    send_welcome.dispatch_later(60, user.id)

Workers claim with SELECT ... FOR UPDATE SKIP LOCKED so any number of them
can run at once, and sleep on LISTEN/NOTIFY instead of hammering the table.
Run with `python circus.py queue:work`.
"""
import importlib
import logging
import signal
import time
import traceback
from datetime import datetime, timedelta, timezone

import psycopg

from srv.config import config
from srv.db import connection as db

log = logging.getLogger("circus.queue")

CHANNEL = "circus_jobs"
_tasks = {}


class Task:
    def __init__(self, fn, queue="default", retries=3, backoff=30, timeout=600, unique=False):
        self.fn = fn
        self.queue = queue
        self.retries = retries
        self.backoff = backoff
        self.timeout = timeout
        self.unique = unique
        self.name = f"{fn.__module__}:{fn.__qualname__}"
        self.__name__ = fn.__name__
        self.__doc__ = fn.__doc__
        _tasks[self.name] = self

    def __call__(self, *args, **kwargs):
        return self.fn(*args, **kwargs)

    def dispatch(self, *args, **kwargs):
        return self._push(None, args, kwargs)

    def dispatch_later(self, delay, *args, **kwargs):
        if isinstance(delay, (int, float)):
            delay = timedelta(seconds=delay)
        return self._push(datetime.now(timezone.utc) + delay, args, kwargs)

    def on(self, queue):
        """my_task.on("slow").dispatch(...)"""
        clone = object.__new__(Task)
        clone.__dict__.update(self.__dict__)
        clone.queue = queue
        return clone

    def _push(self, at, args, kwargs):
        payload = {"args": list(args), "kwargs": kwargs}
        if self.unique:
            exists = db.scalar(
                "SELECT 1 FROM jobs WHERE task = %s AND payload = %s::jsonb AND reserved_at IS NULL",
                [self.name, payload],
            )
            if exists:
                return None
        row = db.select_one(
            "INSERT INTO jobs (queue, task, payload, max_attempts, timeout, available_at) "
            "VALUES (%s, %s, %s, %s, %s, coalesce(%s, now())) RETURNING id",
            [self.queue, self.name, payload, self.retries + 1, self.timeout, at],
        )
        db.execute("SELECT pg_notify(%s, %s)", [CHANNEL, self.queue])
        return row["id"]


def job(fn=None, **opts):
    if fn is not None and callable(fn):
        return Task(fn)
    return lambda f: Task(f, **opts)


def task(name):
    if name not in _tasks:
        module = name.split(":", 1)[0]
        importlib.import_module(module)
    return _tasks[name]


def import_job_modules():
    for m in config("queue.modules", ["app.jobs"]):
        try:
            importlib.import_module(m)
        except ModuleNotFoundError as e:
            if e.name != m:
                raise


CLAIM = """
UPDATE jobs SET reserved_at = now(), attempts = attempts + 1
WHERE id = (
    SELECT id FROM jobs
    WHERE queue = ANY(%s)
      AND available_at <= now()
      AND (reserved_at IS NULL OR reserved_at < now() - make_interval(secs => timeout))
    ORDER BY priority DESC, id
    FOR UPDATE SKIP LOCKED
    LIMIT 1
)
RETURNING *
"""


def claim(queues):
    return db.select_one(CLAIM, [list(queues)])


def run_one(row):
    started = time.perf_counter()
    try:
        t = task(row["task"])
        payload = row["payload"] or {}
        t.fn(*payload.get("args", []), **payload.get("kwargs", {}))
    except Exception as e:
        err = "".join(traceback.format_exception(e))
        if row["attempts"] < row["max_attempts"]:
            backoff = getattr(_tasks.get(row["task"]), "backoff", 30) * row["attempts"]
            db.execute(
                "UPDATE jobs SET reserved_at = NULL, available_at = now() + make_interval(secs => %s), "
                "last_error = %s WHERE id = %s",
                [backoff, err[-4000:], row["id"]],
            )
            log.warning("job %s %s failed (attempt %s), retrying in %ss", row["id"], row["task"], row["attempts"], backoff)
        else:
            with db.transaction():
                db.execute(
                    "INSERT INTO failed_jobs (queue, task, payload, error) VALUES (%s, %s, %s, %s)",
                    [row["queue"], row["task"], row["payload"], err],
                )
                db.execute("DELETE FROM jobs WHERE id = %s", [row["id"]])
            log.error("job %s %s failed permanently: %s", row["id"], row["task"], e)
        return False
    db.execute("DELETE FROM jobs WHERE id = %s", [row["id"]])
    log.info("job %s %s done in %.0fms", row["id"], row["task"], (time.perf_counter() - started) * 1000)
    return True


class Worker:
    def __init__(self, queues=("default",), sleep=5, max_jobs=None, schedule=False, once=False):
        self.queues = list(queues)
        self.sleep = sleep
        self.max_jobs = max_jobs
        self.schedule = schedule
        self.once = once
        self.stopping = False
        self.processed = 0
        self._listen = None

    def stop(self, *_):
        log.info("worker stopping after current job")
        self.stopping = True

    def _listener(self):
        if self._listen is None or self._listen.closed:
            self._listen = psycopg.connect(db.dsn(), autocommit=True)
            self._listen.execute(f"LISTEN {CHANNEL}")
        return self._listen

    def wait(self):
        try:
            conn = self._listener()
            for _ in conn.notifies(timeout=self.sleep, stop_after=1):
                pass
        except psycopg.Error:
            self._listen = None
            time.sleep(self.sleep)

    def run(self):
        import_job_modules()
        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)
        scheduler = None
        if self.schedule:
            from srv.schedule import scheduler as sched, load_schedule
            load_schedule()
            scheduler = sched
        log.info("worker listening on %s", ", ".join(self.queues))
        while not self.stopping:
            if scheduler:
                scheduler.tick()
            row = claim(self.queues)
            if row is None:
                if self.once:
                    break
                self.wait()
                continue
            run_one(row)
            self.processed += 1
            if self.max_jobs and self.processed >= self.max_jobs:
                break
        if self._listen is not None:
            self._listen.close()
        return self.processed


def work_all(queues=("default",)):
    """Drain everything currently runnable. Handy in tests and seeders."""
    import_job_modules()
    count = 0
    while (row := claim(queues)) is not None:
        run_one(row)
        count += 1
    return count
