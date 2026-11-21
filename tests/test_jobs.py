from datetime import datetime

from srv import cache
from srv.db import scalar, select
from srv.queue import job, work_all
from srv.schedule import Cron, Scheduler

calls = []


@job(retries=1, backoff=0)
def record(x, y=0):
    calls.append(x + y)


@job(retries=0)
def explode():
    raise ValueError("boom")


def test_dispatch_and_work():
    calls.clear()
    record.dispatch(1, y=2)
    record.dispatch(5)
    assert scalar("SELECT count(*) FROM jobs") == 2
    assert work_all() == 2
    assert sorted(calls) == [3, 5]
    assert scalar("SELECT count(*) FROM jobs") == 0


def test_delayed_job_waits():
    record.dispatch_later(3600, 1)
    assert work_all() == 0


def test_failed_job_lands_in_failed_jobs():
    explode.dispatch()
    work_all()
    rows = select("SELECT task, error FROM failed_jobs")
    assert len(rows) == 1 and "boom" in rows[0]["error"]


def test_cron():
    c = Cron("*/15 3 * * 1-5")
    assert c.matches(datetime(2026, 1, 5, 3, 30))  # monday
    assert not c.matches(datetime(2026, 1, 4, 3, 30))  # sunday
    assert c.next_after(datetime(2026, 1, 5, 3, 50)) == datetime(2026, 1, 6, 3, 0)


def test_scheduler_runs_once():
    s = Scheduler()
    hits = []
    s.every(hours=1).run(lambda: hits.append(1), name="test tick")
    s.tick(force=True)
    s.tick(force=True)
    assert hits == [1]


def test_cache():
    assert cache.get("k") is None
    assert cache.remember("k", 60, lambda: {"a": 1}) == {"a": 1}
    assert cache.remember("k", 60, lambda: {"a": 2}) == {"a": 1}
    cache._local.clear()
    assert cache.get("k") == {"a": 1}
    cache.forget("k")
    assert cache.get("k") is None


def test_stale_finish_does_not_clobber_a_reclaim():
    from srv.queue import claim, run_one
    record.dispatch(1)
    row = claim(["default"])
    # another worker reclaims it after a timeout
    from srv.db import execute
    execute("UPDATE jobs SET reserved_at = now() + interval '1 second' WHERE id = %s", [row["id"]])
    run_one(row)
    assert scalar("SELECT count(*) FROM jobs") == 1


def test_dead_jobs_are_reaped():
    from srv.db import execute
    from srv.queue import claim, reap
    record.dispatch(1)
    execute("UPDATE jobs SET attempts = max_attempts, reserved_at = now() - interval '2 hours'")
    assert claim(["default"]) is None
    assert reap() == 1
    assert scalar("SELECT count(*) FROM failed_jobs") == 1


def test_cron_step_from_offset():
    c = Cron("5/20 * * * *")
    assert c.minutes == {5, 25, 45}


def test_lambda_needs_a_name():
    import pytest
    s = Scheduler()
    with pytest.raises(ValueError):
        s.every(hours=1).run(lambda: None)


def test_cron_far_away_is_found_quickly():
    import time
    from datetime import datetime, timezone
    from srv.schedule import Cron
    t = time.perf_counter()
    nxt = Cron("0 0 29 2 *").next_after(datetime(2025, 3, 1, tzinfo=timezone.utc))
    assert nxt == datetime(2028, 2, 29, tzinfo=timezone.utc) and time.perf_counter() - t < 0.5
    assert Cron("*/15 * * * *").next_after(datetime(2025, 1, 1, 10, 7, tzinfo=timezone.utc)).minute == 15
