"""
Sessions. Two drivers:

- database: random id in a cookie, payload in the `sessions` table (default)
- cookie:   whole payload signed into the cookie, no db round trip

Flash data set with session.flash() survives exactly one more request.
"""
from srv.config import config
from srv.db import connection as db
from srv.security import sign, token, unsign


class Session:
    def __init__(self, id=None, data=None):
        self.id = id
        self.data = data or {}
        self.dirty = False
        self.regenerated_from = None
        self.destroyed = False
        flash = self.data.get("_flash", {})
        self.data["_flash"] = {"old": flash.get("new", {}), "new": {}}
        if flash.get("new"):
            self.dirty = True

    def get(self, key, default=None):
        return self.data.get(key, default)

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value
        self.dirty = True

    def __contains__(self, key):
        return key in self.data

    def put(self, key, value):
        self[key] = value

    def pull(self, key, default=None):
        if key in self.data:
            self.dirty = True
            return self.data.pop(key)
        return default

    def forget(self, *keys):
        for k in keys:
            if self.data.pop(k, None) is not None:
                self.dirty = True

    def flash(self, key, value):
        self.data["_flash"]["new"][key] = value
        self.dirty = True

    def flashed(self, key=None, default=None):
        old = self.data["_flash"]["old"]
        return old if key is None else old.get(key, default)

    def reflash(self):
        self.data["_flash"]["new"].update(self.data["_flash"]["old"])
        self.dirty = True

    def regenerate(self):
        """New id, same data. Call on login to stop session fixation."""
        self.regenerated_from = self.id
        self.id = token()
        self.dirty = True

    def invalidate(self):
        self.data = {"_flash": {"old": {}, "new": {}}}
        self.regenerate()

    def has_data(self):
        """Anything besides an empty flash: a login, a message, something a controller put here."""
        flash = self.data.get("_flash", {})
        return any(k != "_flash" for k in self.data) or bool(flash.get("new"))

    def public(self):
        return {k: v for k, v in self.data.items() if not k.startswith("_")}


def _no_nul(value):
    """jsonb can't hold \\u0000; one stray NUL in a flashed field shouldn't 500 the request."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, dict):
        return {_no_nul(k): _no_nul(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_no_nul(v) for v in value]
    return value


class DatabaseStore:
    def load(self, sid):
        if not sid or len(sid) > 128:
            return Session(token())
        row = db.select_one(
            "SELECT payload FROM sessions WHERE id = %s AND last_activity > now() - make_interval(mins => %s)",
            [sid, config("session.lifetime", 120)],
        )
        if row is None:
            return Session(token())
        return Session(sid, row["payload"])

    def save(self, session, request):
        if session.regenerated_from:
            db.execute("DELETE FROM sessions WHERE id = %s", [session.regenerated_from])
        user_id = session.get("_user_id")
        db.execute(
            "INSERT INTO sessions (id, user_id, payload, ip_address, user_agent, last_activity) "
            "VALUES (%s, %s, %s, %s, %s, now()) "
            "ON CONFLICT (id) DO UPDATE SET user_id = EXCLUDED.user_id, payload = EXCLUDED.payload, "
            "ip_address = EXCLUDED.ip_address, last_activity = now()",
            [session.id, user_id, _no_nul(session.data), request.ip, (request.headers_get("user-agent") or "")[:500].replace("\x00", "")],
        )

    def touch(self, session):
        # throttle the write: only bump activity once a minute
        db.execute(
            "UPDATE sessions SET last_activity = now() WHERE id = %s AND last_activity < now() - interval '1 minute'",
            [session.id],
        )

    def destroy(self, sid):
        db.execute("DELETE FROM sessions WHERE id = %s", [sid])

    def gc(self):
        return db.execute(
            "DELETE FROM sessions WHERE last_activity < now() - make_interval(mins => %s)",
            [config("session.lifetime", 120)],
        )


class CookieStore:
    def load(self, value):
        data = unsign(value) if value else None
        if not isinstance(data, dict):
            return Session(token())
        return Session(data.pop("_id", token()), data)

    def cookie_value(self, session):
        value = sign({**session.data, "_id": session.id}, max_age=config("session.lifetime", 120) * 60)
        if len(value) > 4000:
            raise RuntimeError("session too big for the cookie driver, use the database driver")
        return value

    def save(self, session, request):
        pass

    def touch(self, session):
        pass

    def destroy(self, sid):
        pass

    def gc(self):
        return 0


def store():
    return CookieStore() if config("session.driver", "database") == "cookie" else DatabaseStore()

