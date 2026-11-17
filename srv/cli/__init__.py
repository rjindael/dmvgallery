"""
`python circus.py <command>`, like artisan.
"""
import argparse
import code
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from srv.config import APP, ROOT, load_env

STUBS = Path(__file__).parent / "stubs"
commands = {}


def command(name, help=""):
    def wrap(fn):
        fn.help = help
        fn.args = getattr(fn, "args", [])
        commands[name] = fn
        return fn
    return wrap


def arg(*a, **kw):
    def wrap(fn):
        fn.args = getattr(fn, "args", [])
        fn.args.insert(0, (a, kw))
        return fn
    return wrap


def out(msg="", color=None):
    codes = {"green": 32, "red": 31, "yellow": 33, "dim": 2, "bold": 1, "cyan": 36}
    if color and sys.stdout.isatty():
        msg = f"\033[{codes[color]}m{msg}\033[0m"
    print(msg)


def stub(template, dest, **values):
    if dest.exists():
        out(f"{dest.relative_to(ROOT)} already exists", "red")
        return False
    text = (STUBS / template).read_text()
    for k, v in values.items():
        text = text.replace("{{ " + k + " }}", v)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text)
    out(f"created {dest.relative_to(ROOT)}", "green")
    return True


def snake(name):
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


# server

def _watched_mtimes():
    mtimes = {}
    for base in (APP, ROOT / "srv"):
        for p in base.rglob("*.py"):
            try:
                mtimes[p] = p.stat().st_mtime
            except OSError:
                pass
    env = ROOT / ".env"
    if env.exists():
        mtimes[env] = env.stat().st_mtime
    return mtimes


@command("serve", "run the dev server (reloads on change)")
@arg("--host", default="127.0.0.1")
@arg("--port", type=int, default=8000)
@arg("--no-reload", action="store_true")
def serve(args):
    if args.no_reload or os.environ.get("CIRCUS_CHILD"):
        from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server
        from socketserver import ThreadingMixIn

        class Server(ThreadingMixIn, WSGIServer):
            daemon_threads = True
            allow_reuse_address = True

        class Quiet(WSGIRequestHandler):
            def log_request(self, *a):
                pass

        from srv.app import create_app
        app = create_app()
        httpd = make_server(args.host, args.port, app, server_class=Server, handler_class=Quiet)
        if not os.environ.get("CIRCUS_CHILD") or os.environ.get("CIRCUS_FIRST") == "1":
            out(f"🎪 circus running at http://{args.host}:{args.port}", "bold")
        httpd.serve_forever()
        return

    first = True
    while True:
        env = {**os.environ, "CIRCUS_CHILD": "1", "CIRCUS_FIRST": "1" if first else "0"}
        proc = subprocess.Popen([sys.executable, *sys.argv], env=env)
        first = False
        before = _watched_mtimes()
        try:
            while proc.poll() is None:
                time.sleep(0.7)
                if _watched_mtimes() != before:
                    out("change detected, reloading", "dim")
                    proc.terminate()
                    proc.wait()
                    break
            else:
                # crashed: wait for a fix before restarting
                while _watched_mtimes() == before:
                    time.sleep(0.7)
        except KeyboardInterrupt:
            proc.terminate()
            proc.wait()
            return


@command("routes", "list registered routes")
def routes(args):
    from srv.app import create_app
    app = create_app()
    width = max((len(r.path) for r in app.router.routes), default=10)
    for r in app.router.routes:
        methods = ",".join(sorted(m for m in r.methods if m != "HEAD"))
        h = r.handler
        target = f"{h[0].__name__}.{h[1]}" if isinstance(h, tuple) else getattr(h, "__qualname__", repr(h))
        mws = f" [{', '.join(m if isinstance(m, str) else m.__name__ for m in r.middleware)}]" if r.middleware else ""
        out(f"{methods:<14} {r.path:<{width}}  {r.name or '':<24} {target}{mws}")


@command("shell", "python repl with the app loaded")
def shell(args):
    from srv.app import create_app
    from srv import db
    import importlib
    import pkgutil
    create_app()
    ns = {"db": db, "table": db.table, "raw": db.raw}
    import app.models as models_pkg
    for m in pkgutil.iter_modules(models_pkg.__path__):
        mod = importlib.import_module(f"app.models.{m.name}")
        for k, v in vars(mod).items():
            if isinstance(v, type) and issubclass(v, db.Model) and v is not db.Model:
                ns[k] = v
    out(f"models: {', '.join(k for k in ns if k[0].isupper()) or 'none'}", "dim")
    code.interact(local=ns, banner="")


# database

@command("migrate", "run pending migrations")
@arg("--pretend", action="store_true", help="print the sql instead of running it")
@arg("--seed", action="store_true")
@arg("--step", action="store_true", help="put each migration in its own batch")
def migrate(args):
    from srv.db import migrator
    ran = migrator.migrate(pretend=args.pretend, step=args.step)
    if not ran:
        out("nothing to migrate", "dim")
    for name, statements in ran:
        if args.pretend:
            out(f"-- {name}", "cyan")
            for s in statements:
                out(s + ";")
        else:
            out(f"migrated {name}", "green")
    if args.seed:
        seed(argparse.Namespace(seeder="DatabaseSeeder"))


@command("migrate:wait", "wait until another process has run every migration")
@arg("--timeout", type=int, default=300)
def migrate_wait(args):
    import time
    from srv.db import migrator
    deadline = time.time() + args.timeout
    while True:
        try:
            left = migrator.pending()
        except Exception:  # migrations table not there yet
            left = ["?"]
        if not left:
            return 0
        if time.time() > deadline:
            out(f"still waiting on {len(left)} migrations", "red")
            return 1
        time.sleep(2)


@command("migrate:rollback", "undo the last batch")
@arg("--step", type=int, default=1)
def rollback(args):
    from srv.db import migrator
    names = migrator.rollback(steps=args.step)
    for n in names:
        out(f"rolled back {n}", "yellow")
    if not names:
        out("nothing to roll back", "dim")


@command("migrate:reset", "roll back every migration")
def reset(args):
    from srv.db import migrator
    for n in migrator.reset():
        out(f"rolled back {n}", "yellow")


@command("migrate:fresh", "drop all tables and re-run every migration")
@arg("--seed", action="store_true")
@arg("--force", action="store_true")
def fresh(args):
    from srv.config import config
    if config("app.env") == "production" and not args.force:
        out("refusing to wipe a production database without --force", "red")
        sys.exit(1)
    from srv.db import migrator
    migrator.wipe()
    out("dropped all tables", "yellow")
    migrate(argparse.Namespace(pretend=False, seed=args.seed, step=False))


@command("migrate:status", "show which migrations have run")
def status(args):
    from srv.db import migrator
    for name, batch in migrator.status():
        if batch:
            out(f"  ran  [{batch}] {name}", "green")
        else:
            out(f"  pending  {name}", "yellow")


@command("db:seed", "run a seeder from app/db/seeders")
@arg("seeder", nargs="?", default="DatabaseSeeder")
def seed(args):
    import importlib
    mod = importlib.import_module(f"app.db.seeders.{snake(args.seeder)}")
    mod.run()
    out(f"seeded {args.seeder}", "green")


@command("db:psql", "open psql against the configured database")
def psql(args):
    from srv.db.connection import dsn
    os.execvp("psql", ["psql", dsn()])


# generators

@command("make:migration", "create a migration file")
@arg("name")
@arg("--create", help="table to create")
@arg("--table", help="table to alter")
def make_migration(args):
    from srv.db.migrator import MIGRATIONS, stub_name
    name = snake(args.name).replace("-", "_")
    table = args.create or args.table
    if not table:
        m = re.match(r"create_(\w+?)_table$", name)
        if m:
            args.create = table = m.group(1)
    kind = "migration.create.py" if args.create else ("migration.table.py" if table else "migration.py")
    stub(kind, MIGRATIONS / f"{stub_name(name)}.py", table=table or "")


@command("make:model", "create a model (optionally with a migration and controller)")
@arg("name")
@arg("-m", "--migration", action="store_true")
@arg("-c", "--controller", action="store_true")
def make_model(args):
    from srv.db.model import plural
    stub("model.py", APP / "models" / f"{snake(args.name)}.py", name=args.name)
    if args.migration:
        table = plural(snake(args.name))
        make_migration(argparse.Namespace(name=f"create_{table}_table", create=table, table=None))
    if args.controller:
        make_controller(argparse.Namespace(name=f"{args.name}Controller", resource=True))


@command("make:controller", "create a controller")
@arg("name")
@arg("-r", "--resource", action="store_true")
def make_controller(args):
    name = args.name if args.name.endswith("Controller") else f"{args.name}Controller"
    base = name.removesuffix("Controller")
    stub(
        "controller.resource.py" if args.resource else "controller.py",
        APP / "controllers" / f"{snake(base)}.py",
        name=name,
        page=base + "s" if not base.endswith("s") else base,
    )


@command("make:page", "create a svelte page component")
@arg("name", help="e.g. Plates/Index")
def make_page(args):
    stub("page.svelte", APP / "ui" / "pages" / f"{args.name}.svelte", name=args.name.split("/")[-1])


@command("make:job", "create a background job")
@arg("name")
def make_job(args):
    path = APP / "jobs" / f"{snake(args.name)}.py"
    if stub("job.py", path, name=snake(args.name)):
        init = APP / "jobs" / "__init__.py"
        init.touch()
        line = f"from app.jobs import {snake(args.name)}  # noqa: F401\n"
        if line not in init.read_text():
            with open(init, "a") as f:
                f.write(line)


@command("make:seeder", "create a seeder")
@arg("name")
def make_seeder(args):
    stub("seeder.py", APP / "db" / "seeders" / f"{snake(args.name)}.py", name=args.name)


# queue / schedule

@command("queue:work", "process background jobs")
@arg("--queue", default="default", help="comma separated, earlier ones first")
@arg("--sleep", type=float, default=5)
@arg("--max-jobs", type=int)
@arg("--once", action="store_true", help="stop when the queue is empty")
@arg("--schedule", action="store_true", help="also run the scheduler in this worker")
def queue_work(args):
    from srv.app import create_app
    from srv.queue import Worker
    create_app()
    n = Worker(
        queues=[q.strip() for q in args.queue.split(",")],
        sleep=args.sleep,
        max_jobs=args.max_jobs,
        schedule=args.schedule,
        once=args.once,
    ).run()
    out(f"processed {n} jobs", "dim")


@command("queue:health", "exit 0 if the database is reachable (for the worker healthcheck)")
def queue_health(args):
    from srv.db import scalar
    try:
        scalar("SELECT 1")
        return 0
    except Exception as e:
        out(str(e), "red")
        return 1


@command("queue:failed", "list failed jobs")
def queue_failed(args):
    from srv.db import select
    for r in select("SELECT id, task, failed_at, split_part(error, E'\\n', 1) AS err FROM failed_jobs ORDER BY id DESC LIMIT 50"):
        out(f"{r['id']:>6}  {r['failed_at']:%Y-%m-%d %H:%M}  {r['task']}", "red")


@command("queue:retry", "push failed jobs back on the queue")
@arg("ids", nargs="*", help="ids, or nothing for all")
def queue_retry(args):
    from srv.db import execute, select, transaction
    from srv.queue import import_job_modules, task
    import_job_modules()
    where = "WHERE id = ANY(%s)" if args.ids else ""
    params = [[int(i) for i in args.ids]] if args.ids else []
    with transaction():
        # delete and requeue in one go: nothing can fail in between and get lost
        rows = select("DELETE FROM failed_jobs " + where + " RETURNING queue, task, payload", params)
        for r in rows:
            try:  # back on the queue with the task's own retries and timeout
                t = task(r["task"])
                attempts, timeout = t.retries + 1, t.timeout
            except Exception:
                attempts, timeout = 1, 600
            execute(
                "INSERT INTO jobs (queue, task, payload, max_attempts, timeout) VALUES (%s, %s, %s, %s, %s)",
                [r["queue"], r["task"], r["payload"], attempts, timeout],
            )
    execute("NOTIFY circus_jobs")
    out(f"retried {len(rows)} jobs", "green")


@command("schedule:run", "run the scheduler loop")
def schedule_run(args):
    from srv.app import create_app
    from srv.queue import import_job_modules
    from srv.schedule import load_schedule, scheduler
    create_app()
    import_job_modules()
    load_schedule()
    out(f"{len(scheduler.entries)} scheduled tasks", "dim")
    scheduler.run_forever()


@command("schedule:list", "show scheduled tasks")
def schedule_list(args):
    from srv.queue import import_job_modules
    from srv.schedule import load_schedule, scheduler
    import_job_modules()
    load_schedule()
    for e in scheduler.entries:
        when = e.cron.expr if e.cron else f"every {e.interval}"
        out(f"{when:<20} {e.name}")


# misc

@command("key:generate", "write a fresh APP_KEY into .env")
@arg("--show", action="store_true")
def key_generate(args):
    from srv.security import generate_key
    key = generate_key()
    if args.show:
        out(key)
        return
    env = ROOT / ".env"
    if not env.exists():
        example = ROOT / ".env.example"
        env.write_text(example.read_text() if example.exists() else "")
    text = env.read_text()
    if re.search(r"^APP_KEY=.*$", text, re.M):
        text = re.sub(r"^APP_KEY=.*$", f"APP_KEY={key}", text, flags=re.M)
    else:
        text = f"APP_KEY={key}\n" + text
    env.write_text(text)
    out("APP_KEY set", "green")


@command("cache:clear", "empty the cache table")
def cache_clear(args):
    from srv import cache
    cache.flush()
    out("cache cleared", "green")


@command("session:gc", "delete expired sessions and cache rows")
def session_gc(args):
    from srv import cache
    from srv.http.session import store
    out(f"removed {store().gc()} sessions, {cache.gc()} cache rows", "green")


@command("test", "run the test suite")
@arg("rest", nargs=argparse.REMAINDER)
def test(args):
    os.execvp(sys.executable, [sys.executable, "-m", "pytest", *args.rest])


def _load_app_commands():
    import importlib
    try:
        importlib.import_module("app.commands")
    except ModuleNotFoundError as e:
        if e.name != "app.commands":
            raise


def main(argv=None):
    load_env()
    sys.path.insert(0, str(ROOT))
    _load_app_commands()
    parser = argparse.ArgumentParser(prog="circus", description="🎪 circus")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    for name, fn in commands.items():
        p = sub.add_parser(name, help=fn.help)
        for a, kw in fn.args:
            p.add_argument(*a, **kw)
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return
    commands[args.command](args)
