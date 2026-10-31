import getpass
import json

from srv.cli import arg, command, out


@command("plates:sources", "list the public records sources we know about")
def sources(args):
    from app.scrapers import CATALOG
    for s in CATALOG.values():
        out(f"{s.state}  {s.slug:<24} {s.title}")


@command("plates:scrape", "download and import plate data")
@arg("slugs", nargs="*", help="sources to scrape, defaults to all of them")
@arg("--force", action="store_true", help="re-download and re-import even if unchanged")
@arg("--queue", action="store_true", help="push onto the job queue instead of running here")
def scrape(args):
    from app.scrapers import CATALOG
    from app.scrapers.ingest import run, seed_states
    from srv.app import create_app
    create_app(routes=None)
    seed_states()
    slugs = args.slugs or list(CATALOG)
    if args.queue:
        from app.jobs.scrape import scrape_source
        for slug in slugs:
            scrape_source.dispatch(slug, force=args.force)
        out(f"queued {len(slugs)} sources", "green")
        return
    failed = 0
    for slug in slugs:
        try:
            result = run(slug, force=args.force)
            if result.get("skipped"):
                out(f"  {slug}: unchanged", "dim")
            else:
                out(f"  {slug}: {result['total']} plates ({result['changed']} changed, {result['removed']} removed)", "green")
        except Exception as e:
            failed += 1
            out(f"  {slug}: {type(e).__name__}: {e}", "red")
    if failed:
        raise SystemExit(1)


@command("plates:stats", "quick numbers")
def stats(args):
    from app.stats import overview
    from srv.app import create_app
    create_app(routes=None)
    out(json.dumps(overview(), indent=2, default=str))

def _boot():
    from srv.app import create_app
    create_app(routes=None)


@command("users:create", "make an account (works even when sign ups are closed)")
@arg("name")
@arg("email")
@arg("--password", help="leave off to be asked for it")
def create_user(args):
    _boot()
    from app.models.user import User
    from srv.validation import validate
    from srv.http.errors import ValidationError
    password = args.password or getpass.getpass("Password: ")
    try:
        data = validate({"name": args.name, "email": args.email, "password": password},
                        {"name": "required|string|max:100", "email": "required|email|unique:users,email", "password": "required|string|min:8"})
    except ValidationError as e:
        for field, msgs in e.errors.items():
            out(f"{field}: {msgs[0]}", "red")
        return 1
    user = User.create(**data)
    out(f"created {user.email} (id {user.id})", "green")


@command("users:invite", "make an invite code for invite-only sign ups")
@arg("--uses", type=int, default=1, help="how many people can use it (0 = unlimited)")
@arg("--days", type=int, default=None, help="expire after this many days")
@arg("--note", default=None, help="who it's for, so you remember")
def invite(args):
    _boot()
    from app.models.invite import Invite
    from srv.config import config
    inv = Invite.make(max_uses=args.uses or None, note=args.note, days=args.days)
    base = (config("app.url") or "").rstrip("/")
    out(inv.code, "bold")
    if base:
        out(f"{base}/register?invite={inv.code}", "dim")


@command("users:invites", "list invite codes and how much they've been used")
def invites(args):
    _boot()
    from app.models.invite import Invite
    for inv in Invite.query().order_by("-id").limit(100).get():
        cap = "unlimited" if inv.max_uses is None else f"{inv.uses}/{inv.max_uses}"
        who = f"user {inv.user_id}" if inv.user_id else "cli"
        out(f"{inv.code}  {cap:>10}  {who:<10}  {inv.note or ''}")
