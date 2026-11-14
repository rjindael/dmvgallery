"""
Recurring work, defined in app/schedule.py:

    from srv.schedule import scheduler

    scheduler.every(minutes=30).dispatch(refresh_stats)
    scheduler.cron("0 4 * * *").dispatch(scrape_everything)
    scheduler.every(hours=1).run(lambda: Session.gc())

Runs inside `queue:work --schedule` or standalone `schedule:run`.
Last-run times are kept in the db and guarded by advisory locks, so
running several schedulers won't double fire.
"""
import importlib
import logging
import time
import zlib
from datetime import datetime, timedelta, timezone

from srv.db import connection as db

log = logging.getLogger("circus.schedule")


def _field(spec, lo, hi):
    out = set()
    for part in spec.split(","):
        step = 1
        stepped = "/" in part
        if stepped:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = map(int, part.split("-"))
        else:
            # "5/10" means 5, 15, 25... not just 5
            a = int(part)
            b = hi if stepped else a
        out.update(range(a, b + 1, step))
    return out


class Cron:
    def __init__(self, expr):
        m, h, dom, mon, dow = expr.split()
        self.expr = expr
        self.minutes = _field(m, 0, 59)
        self.hours = _field(h, 0, 23)
        self.days = _field(dom, 1, 31)
        self.months = _field(mon, 1, 12)
        self.weekdays = {d % 7 for d in _field(dow, 0, 7)}
        self.any_day = dom == "*"
        self.any_weekday = dow == "*"

    def matches(self, t):
        if t.minute not in self.minutes or t.hour not in self.hours or t.month not in self.months:
            return False
        day_ok = t.day in self.days
        wd_ok = (t.isoweekday() % 7) in self.weekdays
        if self.any_day and self.any_weekday:
            return True
        if self.any_day:
            return wd_ok
        if self.any_weekday:
            return day_ok
        return day_ok or wd_ok

    def next_after(self, t):
        """Next minute this fires after t. Walks days, not minutes, so a Feb 29 cron (up to 8 years
        away) is still quick to find."""
        start = t.replace(second=0, microsecond=0) + timedelta(minutes=1)
        day = start.replace(hour=0, minute=0)
        hours, minutes = sorted(self.hours), sorted(self.minutes)
        for _ in range(366 * 9):
            probe = day.replace(hour=hours[0], minute=minutes[0])
            if probe.month in self.months and self._day_ok(probe):
                for h in hours:
                    for m in minutes:
                        cand = day.replace(hour=h, minute=m)
                        if cand >= start:
                            return cand
            day += timedelta(days=1)
        raise ValueError(f"cron {self.expr!r} never fires")

    def _day_ok(self, t):
        day_ok = t.day in self.days
        wd_ok = (t.isoweekday() % 7) in self.weekdays
        if self.any_day and self.any_weekday:
            return True
        if self.any_day:
            return wd_ok
        if self.any_weekday:
            return day_ok
        return day_ok or wd_ok


class Entry:
    def __init__(self, interval=None, cron=None):
        self.interval = interval
        self.cron = Cron(cron) if cron else None
        self.fn = None
        self.name = None

    def run(self, fn, name=None):
        name = name or getattr(fn, "__qualname__", None)
        if not name or "<lambda>" in name:
            raise ValueError("give lambdas a name: scheduler.every(...).run(fn, name=\"...\")")
        self.fn = fn
        self.name = name
        return self

    def dispatch(self, task, *args, **kwargs):
        self.fn = lambda: task.dispatch(*args, **kwargs)
        extra = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
        self.name = f"dispatch {task.name}({extra})"
        return self

    def due(self, last, now):
        if last is None:
            return self.cron is None or self.cron.matches(now)
        if self.interval:
            return now - last >= self.interval
        return self.cron.next_after(last) <= now

    @property
    def lock_id(self):
        return zlib.crc32(self.name.encode()) & 0x7FFFFFFF


class Scheduler:
    def __init__(self):
        self.entries = []
        self._last_tick = 0

    def every(self, seconds=0, minutes=0, hours=0, days=0):
        e = Entry(interval=timedelta(seconds=seconds, minutes=minutes, hours=hours, days=days))
        self.entries.append(e)
        return e

    def cron(self, expr):
        e = Entry(cron=expr)
        self.entries.append(e)
        return e

    def daily(self, at="00:00"):
        h, m = at.split(":")
        return self.cron(f"{int(m)} {int(h)} * * *")

    def hourly(self):
        return self.cron("0 * * * *")

    def tick(self, force=False):
        if not force and time.time() - self._last_tick < 20:
            return []
        self._last_tick = time.time()
        now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
        ran = []
        for e in self.entries:
            if e.fn is None:
                continue
            try:
                fire = self._claim(e, now)
            except Exception:
                log.exception("scheduled task %s: couldn't check whether it's due", e.name)
                continue
            if not fire:
                continue
            try:
                e.fn()
                ran.append(e.name)
                log.info("scheduled: %s", e.name)
            except Exception:
                log.exception("scheduled task %s failed", e.name)
        return ran

    def _claim(self, e, now):
        """True if this entry is due and we got it (the advisory lock stops other schedulers)."""
        with db.transaction():
            if not db.scalar("SELECT pg_try_advisory_xact_lock(%s)", [e.lock_id]):
                return False
            last = db.scalar("SELECT last_run FROM schedule_runs WHERE name = %s", [e.name])
            if not e.due(last, now):
                return False
            db.execute(
                "INSERT INTO schedule_runs (name, last_run) VALUES (%s, %s) "
                "ON CONFLICT (name) DO UPDATE SET last_run = EXCLUDED.last_run",
                [e.name, now],
            )
            return True

    def validate(self):
        """Checked once when the schedule loads, so a mistake fails at startup instead of every tick."""
        names = [e.name for e in self.entries if e.fn]
        if len(names) != len(set(names)):
            dupes = sorted({n for n in names if names.count(n) > 1})
            raise ValueError(f"scheduled tasks need unique names: {', '.join(dupes)}")

    def run_forever(self):
        while True:
            self.tick()
            time.sleep(20)


scheduler = Scheduler()


def load_schedule():
    try:
        importlib.import_module("app.schedule")
    except ModuleNotFoundError as e:
        if e.name != "app.schedule":
            raise
    scheduler.validate()
