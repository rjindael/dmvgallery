"""App commands: python circus.py users:create, users:invite, users:invites."""
import getpass

from srv.cli import arg, command, out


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
