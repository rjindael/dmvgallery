import base64
import hashlib
import hmac
import json
import secrets
import time

from srv.config import config


def app_key():
    key = config("app.key")
    if not key:
        raise RuntimeError("APP_KEY is not set, run `python circus.py key:generate`")
    if key.startswith("base64:"):
        return base64.b64decode(key[7:])
    return key.encode()


def generate_key():
    return "base64:" + base64.b64encode(secrets.token_bytes(32)).decode()


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def sign(data, max_age=None):
    """Tamper-proof (not encrypted) token for any json-able value."""
    payload = {"d": data}
    if max_age:
        payload["e"] = int(time.time()) + int(max_age)
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    mac = _b64(hmac.new(app_key(), body.encode(), hashlib.sha256).digest())
    return f"{body}.{mac}"


def unsign(token):
    try:
        body, mac = token.rsplit(".", 1)
    except (ValueError, AttributeError):
        return None
    expected = _b64(hmac.new(app_key(), body.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(mac, expected):
        return None
    try:
        payload = json.loads(_unb64(body))
    except ValueError:
        return None
    if "e" in payload and payload["e"] < time.time():
        return None
    return payload.get("d")


# scrypt params: ~16MB memory, OWASP's minimum for that memory (p=5), a few hundred ms a login
N, R, P = 2**14, 8, 5
# older settings we still accept (and rehash on the next login). anything else is refused,
# so a stored hash can't make us burn minutes of cpu
ACCEPTED = {(2**14, 8, 1), (N, R, P)}


def hash_password(password):
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${_b64(salt)}${_b64(dk)}"


def check_password(password, hashed):
    try:
        algo, n, r, p, salt, dk = hashed.split("$")
    except (ValueError, AttributeError):
        return False
    if algo != "scrypt":
        return False
    try:
        if (int(n), int(r), int(p)) not in ACCEPTED:
            return False
    except ValueError:
        return False
    test = hashlib.scrypt(password.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), dklen=len(_unb64(dk)))
    return hmac.compare_digest(test, _unb64(dk))


def needs_rehash(hashed):
    return not hashed.startswith(f"scrypt${N}${R}${P}$")


def token(n=32):
    return secrets.token_urlsafe(n)
