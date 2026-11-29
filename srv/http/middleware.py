"""
Middleware are plain callables: mw(request, next) -> Response.
Parameterised ones are referenced by string, e.g. "throttle:60,1".
"""
import hmac
import ipaddress
import logging
import random
import threading
import time

from srv.config import config
from srv.http.errors import HttpError
from srv.http.response import JsonResponse, RedirectResponse, to_response
from srv.http.session import CookieStore, store
from srv.security import token

log = logging.getLogger("circus.http")

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def _cookie_opts(request):
    return dict(
        max_age=config("session.lifetime", 120) * 60 if not config("session.expire_on_close") else None,
        secure=config("session.secure", False) or request.is_secure,
        same_site=config("session.same_site", "Lax"),
    )


def start_session(request, next):
    s = store()
    name = config("session.cookie", "circus_session")
    csrf_name = config("session.csrf_cookie", "circus_csrf")

    # the csrf token lives in its own cookie, so a visitor who's only reading never needs a session row
    seed = request.cookies.get(csrf_name) or ""
    request.csrf_seed, request.csrf_rotated = (seed, False) if len(seed) >= 32 else (token(32), True)

    request.session = s.load(request.cookies.get(name))
    response = to_response(next(request))

    if request.csrf_rotated:
        response.set_cookie(csrf_name, request.csrf_seed, **_cookie_opts(request))

    flash = getattr(response, "_flash", None)
    if flash:
        for k, v in flash.items():
            request.session.flash(k, v)

    session = request.session
    if session.destroyed:
        s.destroy(session.id)
        response.delete_cookie(name)
        return response

    # hover prefetches read pages, they don't change the session (or use up its flash)
    if request.headers_get("x-circus-prefetch"):
        return response

    is_new = request.cookies.get(name) != session.id
    if is_new and not session.has_data():
        # nothing worth keeping: no row, no cookie. if this was a logout, the old row and cookie go
        if session.regenerated_from:
            s.destroy(session.regenerated_from)
            response.delete_cookie(name)
        return response
    if session.dirty or is_new:
        s.save(session, request)
    else:
        s.touch(session)

    if isinstance(s, CookieStore):
        value = s.cookie_value(session)
        if value == request.cookies.get(name) and not session.dirty:
            return response
    else:
        value = session.id
        if not is_new:
            return response

    response.set_cookie(name, value, **_cookie_opts(request))
    return response


def verify_csrf(request, next):
    if request.method in SAFE_METHODS or request.session is None:
        return next(request)
    if any(request.path.startswith(p) for p in config("session.csrf_except", [])):
        return next(request)
    sent = request.headers_get("x-csrf-token") or request.input("_token") or ""
    if not isinstance(sent, str) or not hmac.compare_digest(sent, request.csrf_token):
        raise HttpError(419, "Page expired, refresh and try again")
    return next(request)


def load_user(request, next):
    from srv.auth import user_from_session
    if request.session is not None:
        request.user = user_from_session(request.session)
    return next(request)


def auth(request, next):
    if request.user is None:
        if request.wants_json:
            raise HttpError(401)
        if request.session is not None:
            request.session["_intended"] = request.url
        return RedirectResponse(config("auth.login_path", "/login"))
    return next(request)


def guest(request, next):
    if request.user is not None:
        return RedirectResponse(config("auth.home_path", "/"))
    return next(request)


def security_headers(request, next):
    response = to_response(next(request))
    h = response.headers
    h.setdefault("X-Content-Type-Options", "nosniff")
    h.setdefault("X-Frame-Options", "SAMEORIGIN")
    h.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.is_secure:
        h.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


def cors(request, next):
    origins = config("app.cors_origins", [])
    origin = request.headers_get("origin")
    allowed = origin and ("*" in origins or origin in origins)
    if request.method == "OPTIONS" and allowed:
        response = to_response(None)
    else:
        response = to_response(next(request))
    if allowed:
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Vary"] = "Origin"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-CSRF-Token, X-Circus"
    return response


class _Window:
    """In-process fixed window counter. Good enough for one box; swap for db for many."""

    def __init__(self):
        self.lock = threading.Lock()
        self.hits = {}

    def hit(self, key, limit, seconds):
        now = time.time()
        with self.lock:
            start, count = self.hits.get(key, (now, 0))
            if now - start >= seconds:
                start, count = now, 0
            count += 1
            self.hits[key] = (start, count)
            if len(self.hits) > 100_000:
                self.hits = {k: v for k, v in self.hits.items() if now - v[0] < seconds}
            return count <= limit, max(0, limit - count), int(start + seconds - now)


_window = _Window()


def _db_hit(key, limit, seconds):
    """Same fixed window, kept in postgres so every worker and server shares the count."""
    from srv.db import connection as db
    row = db.select_one(
        "INSERT INTO rate_limits AS r (key, window_start, hits) VALUES (%s, now(), 1) "
        "ON CONFLICT (key) DO UPDATE SET "
        "hits = CASE WHEN r.window_start <= now() - make_interval(secs => %s) THEN 1 ELSE r.hits + 1 END, "
        "window_start = CASE WHEN r.window_start <= now() - make_interval(secs => %s) THEN now() ELSE r.window_start END "
        "RETURNING hits, extract(epoch FROM (window_start + make_interval(secs => %s) - now()))::int AS reset",
        [key, seconds, seconds, seconds],
    )
    if random.random() < 0.002:
        db.execute("DELETE FROM rate_limits WHERE window_start < now() - interval '1 day'")
    return row["hits"] <= limit, max(0, limit - row["hits"]), max(0, row["reset"])


def _hit(key, limit, seconds):
    if config("app.throttle_store", "memory") == "database":
        try:
            return _db_hit(key, limit, seconds)
        except Exception as e:  # no table yet (before migrating): fall back rather than lock everyone out
            log.warning("rate limit store unavailable, using memory: %s", e)
    return _window.hit(key, limit, seconds)


def ip_bucket(ip):
    """IPv6 users get a whole /64 each, so count the /64 rather than one address in it."""
    try:
        addr = ipaddress.ip_address(ip or "")
    except ValueError:
        return ip or "?"
    if addr.version == 6:
        return str(ipaddress.ip_network(f"{addr}/64", strict=False))
    return str(addr)


def throttle_key(key, limit, minutes=1):
    """Throttle on anything, not just the route and ip: throttle_key(f"login|{email}", 10)."""
    ok, _, reset = _hit(key, int(limit), float(minutes) * 60)
    if not ok:
        raise HttpError(429, headers={"Retry-After": str(reset)})


def throttle_check(key, limit, minutes=1):
    """Raise 429 if key is already over its limit, without counting this request.
    Pair it with throttle_key on failure, so only failures use up the allowance."""
    seconds = float(minutes) * 60
    if config("app.throttle_store", "memory") == "database":
        try:
            from srv.db import connection as db
            row = db.select_one(
                "SELECT hits, extract(epoch FROM (window_start + make_interval(secs => %s) - now()))::int AS reset "
                "FROM rate_limits WHERE key = %s AND window_start > now() - make_interval(secs => %s)",
                [seconds, key, seconds],
            )
            if row and row["hits"] >= int(limit):
                raise HttpError(429, headers={"Retry-After": str(max(0, row["reset"]))})
            return
        except HttpError:
            raise
        except Exception:
            pass
    start, count = _window.hits.get(key, (0, 0))
    if time.time() - start < seconds and count >= int(limit):
        raise HttpError(429, headers={"Retry-After": str(int(start + seconds - time.time()))})


def reset_throttle():
    """Forget every counter (tests, mostly)."""
    _window.hits.clear()
    try:
        from srv.db import connection as db
        db.execute("DELETE FROM rate_limits")
    except Exception:
        pass


def throttle(limit=60, minutes=1):
    limit, minutes = int(limit), float(minutes)

    def mw(request, next):
        key = f"{request.route.path if request.route else request.path}|{request.user.key if request.user else ip_bucket(request.ip)}"
        ok, remaining, reset = _hit(key, limit, minutes * 60)
        if not ok:
            raise HttpError(429, headers={"Retry-After": str(reset)})
        response = to_response(next(request))
        response.headers["X-RateLimit-Limit"] = str(limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        return response
    return mw


def json_errors(request, next):
    """Turn HttpErrors into json for api routes."""
    try:
        return next(request)
    except HttpError as e:
        return JsonResponse({"message": e.message}, e.status, e.headers)


BUILTIN = {
    "session": start_session,
    "csrf": verify_csrf,
    "user": load_user,
    "auth": auth,
    "guest": guest,
    "security_headers": security_headers,
    "cors": cors,
    "throttle": throttle,
    "json_errors": json_errors,
}

_resolved = {}


def resolve(spec, extra=None):
    if callable(spec):
        return spec
    if spec in _resolved:
        return _resolved[spec]
    name, _, args = spec.partition(":")
    registry = {**BUILTIN, **(extra or {})}
    if name not in registry:
        raise KeyError(f"unknown middleware {name!r}")
    mw = registry[name]
    if args:
        mw = mw(*args.split(","))
    _resolved[spec] = mw
    return mw


def pipeline(middleware, handler, on_error=None):
    """
    Each layer's exceptions get rendered right there, so outer layers
    (sessions especially) always see a real response.
    """
    def run(i, request):
        try:
            if i == len(middleware):
                return to_response(handler(request))
            return to_response(middleware[i](request, lambda r: run(i + 1, r)))
        except Exception as e:
            if on_error is None:
                raise
            return on_error(request, e)
    return lambda request: run(0, request)
