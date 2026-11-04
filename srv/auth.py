"""
Session auth against the app's User model (app.models.user.User by default).

    user = attempt(request, email, password)
    login(request, user) / logout(request)
"""
import importlib

from srv.config import config
from srv.security import check_password, hash_password, needs_rehash


def user_model():
    path = config("auth.model", "app.models.user.User")
    module, _, name = path.rpartition(".")
    return getattr(importlib.import_module(module), name)


def user_from_session(session):
    uid = session.get("_user_id")
    if uid is None:
        return None
    user = user_model().query().find(uid)
    if user is None:
        session.forget("_user_id")
    return user


def public_user(user):
    if user is None:
        return None
    return user.to_dict()


def attempt(request, identifier, password, field="email"):
    Model = user_model()
    user = Model.query().where(field, identifier).first()
    if user is None:
        # still burn the time a real check takes so lookups don't leak via timing
        check_password(password, _dummy_hash())
        return None
    if not check_password(password, user.password):
        return None
    if needs_rehash(user.password):
        fresh = hash_password(password)
        if hasattr(user, "set_hashed_password"):
            user.set_hashed_password(fresh)
        else:
            user.password = fresh
        user.save()
    login(request, user)
    return user


_dummy = None


def _dummy_hash():
    global _dummy
    if _dummy is None:
        _dummy = hash_password("not a real password")
    return _dummy


def login(request, user):
    request.session.regenerate()
    # a fresh csrf token too: one picked up before login (or planted) stops working
    request.session.forget("_token")
    request.session["_user_id"] = user.key
    request.user = user


def logout(request):
    request.session.invalidate()
    request.user = None


def intended(request, default="/"):
    return request.session.pull("_intended", default) if request.session else default
