from psycopg.errors import UniqueViolation

from app.models.invite import Invite
from app.models.user import User
from srv import auth
from srv.config import config
from srv.db.connection import transaction
from srv.http.errors import ValidationError, abort
from srv.http.middleware import ip_bucket, throttle_check, throttle_key
from srv.security import hash_password
from srv.http.response import redirect
from srv.view import render


def registration():
    mode = config("auth.registration", "open")
    return mode if mode in ("open", "invite", "closed") else "closed"


class AuthController:
    def login_form(self, request):
        return render("Auth/Login", {"registration": registration()}, title="Sign in")

    def login(self, request):
        data = request.validate({"email": "required|email|max:254", "password": "required|string|max:200"})
        # failures only, per account+address and per account: someone hammering your email can't lock
        # you out from your own address, but guesses spread over many addresses still slow down
        email = data["email"].lower()
        keys = [(f"login|{email}|{ip_bucket(request.ip)}", 10), (f"login|{email}", 50)]
        for key, limit in keys:
            throttle_check(key, limit, 15)
        if auth.attempt(request, data["email"], data["password"]) is None:
            for key, limit in keys:
                throttle_key(key, limit, 15)
            raise ValidationError({"email": ["Those credentials don't match our records."]})
        return redirect(auth.intended(request), 303)

    def register_form(self, request):
        return render("Auth/Register", {
            "registration": registration(),
            "invite": (request.input("invite") or "")[:64],
        }, title="Create an account")

    def register(self, request):
        mode = registration()
        if mode == "closed":
            abort(403, "Registration is closed.")
        rules = {
            "name": "required|string|max:100",
            "email": "required|email|max:255|unique:users,email",
            "password": "required|string|min:8|max:200|confirmed",
        }
        if mode == "invite":
            rules["invite"] = "required|string|max:64"
        data = request.validate(rules, {"invite.required": "An invite code is required to create an account."})
        code = data.pop("invite", None)
        # scrypt takes a while; do it before the transaction so the invite row and a connection aren't held for it
        hashed = hash_password(data.pop("password"))
        with transaction():
            invited_by = None
            if mode == "invite":
                invited_by = Invite.redeem(code)
                if invited_by is False:
                    raise ValidationError({"invite": ["That invite code is not valid or has already been used."]})
            try:
                user = User(**data)
                user.set_hashed_password(hashed)
                user.save()
            except UniqueViolation:  # two sign ups with the same email at the same moment
                raise ValidationError({"email": ["That email is already taken."]})
            if invited_by:
                user.invited_by = invited_by
                user.save()
        auth.login(request, user)
        request.session.flash("success", "Your account has been created.")
        return redirect("/", 303)

    def invite(self, request):
        """A member's referral link, when the site is invite only."""
        if registration() != "invite" or not config("auth.referrals", True):
            abort(404)
        invite = Invite.referral(request.user)
        joined = User.where("invited_by", request.user.id).count()
        return render("Auth/Invite", {
            "link": f"{request.scheme}://{request.host}/register?invite={invite.code}",
            "joined": joined,
        }, title="Invite")

    def logout(self, request):
        auth.logout(request)
        return redirect("/", 303)
