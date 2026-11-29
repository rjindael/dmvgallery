from srv.http.router import Router


def test_home_renders_shell(client):
    r = client.get("/")
    assert r.status == 200
    assert 'id="app"' in r.text
    assert r.page["component"] == "Home"
    assert "csrf_token" in r.page["props"]
    # just reading doesn't make a session (or a row for it), only the csrf cookie
    assert "circus_csrf" in client.cookies and "circus_session" not in client.cookies
    from srv.db.connection import scalar
    assert scalar("SELECT count(*) FROM sessions") == 0


def test_circus_json(client):
    r = client.get("/", circus=True)
    assert r.headers["x-circus"] == "true"
    assert r.json()["component"] == "Home"


def test_version_mismatch_forces_reload(client):
    r = client.get("/", circus=True, headers={"X-Circus-Version": "stale"})
    assert r.status == 409
    assert r.headers["x-circus-location"] == "/"


def test_404_and_405(client):
    assert client.get("/nope").status == 404
    assert client.request("DELETE", "/login").status == 405
    assert client.get("/api/nope").json()["message"] == "Not Found"


def test_csrf_required(client):
    r = client.post("/login", {"email": "a@b.co", "password": "x"})
    assert r.status == 419


def test_register_login_logout(client):
    client.get("/register")
    r = client.post("/register", {
        "name": "Rj", "email": "rj@example.com", "password": "hunter2hunter2",
        "password_confirmation": "hunter2hunter2",
    })
    assert r.status == 303 and r.location == "/"
    home = client.get("/")
    assert home.page["props"]["auth"]["user"]["email"] == "rj@example.com"
    assert "password" not in home.page["props"]["auth"]["user"]
    assert home.page["props"]["flash"]["success"] == "Your account has been created."

    assert client.get("/login").status == 302  # guest only
    client.post("/logout")
    assert client.get("/").page["props"]["auth"]["user"] is None

    client.get("/login")
    bad = client.post("/login", {"email": "rj@example.com", "password": "wrong"}, headers={"Referer": "/login"})
    assert bad.status == 303
    errors = client.get("/login").page["props"]["errors"]
    assert "email" in errors

    ok = client.post("/login", {"email": "RJ@example.com", "password": "hunter2hunter2"})
    assert ok.status == 303
    assert client.get("/").page["props"]["auth"]["user"]["name"] == "Rj"


def test_validation_json(client):
    client.get("/")
    r = client.post("/register", json_body={"email": "bad"}, headers={"Accept": "application/json"})
    assert r.status == 422
    body = r.json()
    assert set(body["errors"]) == {"name", "email", "password"}


def test_json_route(client):
    assert client.get("/api/health").json() == {"ok": True}
    assert "circus_session" not in client.cookies


def test_router_params_and_urls():
    r = Router()
    r.get("/plates/{id:int}", lambda req, id: id, name="plate")
    r.get("/states/{code:alpha}/{page?}", lambda req, **kw: kw, name="state")
    route, params = r.resolve("GET", "/plates/42")
    assert params == {"id": 42}
    assert r.url("plate", id=7, ref="x") == "/plates/7?ref=x"
    assert r.resolve("GET", "/states/CA")[1] == {"code": "CA"}
    assert r.resolve("GET", "/states/CA/2")[1] == {"code": "CA", "page": "2"}
    assert r.url("state", code="NY") == "/states/NY"


def test_static_files(client, tmp_path):
    from srv.config import APP
    f = APP / "static" / "test.txt"
    f.write_text("hello")
    try:
        r = client.get("/static/test.txt")
        assert r.status == 200 and r.text == "hello"
        assert client.get("/static/test.txt", headers={"If-None-Match": r.headers["etag"]}).status == 304
        assert client.get("/static/../routes.py").status == 404
    finally:
        f.unlink()


def test_no_open_redirect_on_trailing_slash():
    r = Router()
    r.get("/{x}", lambda req, x: x)
    import pytest
    from srv.http.errors import HttpError
    with pytest.raises(HttpError) as e:
        r.resolve("GET", "/\\evil.com/")
    assert e.value.status == 404
    with pytest.raises(HttpError) as e:
        r.resolve("GET", "/ok/")
    assert e.value.status == 404 or e.value.headers.get("Location") == "/ok"


def test_forwarded_headers_need_a_trusted_proxy():
    from srv.config import set_config
    from srv.http.request import Request
    env = {"REMOTE_ADDR": "10.0.0.5", "HTTP_X_FORWARDED_FOR": "6.6.6.6", "HTTP_HOST": "site", "wsgi.url_scheme": "http"}
    set_config("app.trusted_proxies", [])
    assert Request(dict(env)).ip == "10.0.0.5"
    set_config("app.trusted_proxies", ["10.0.0.5"])
    assert Request(dict(env)).ip == "6.6.6.6"
    set_config("app.trusted_proxies", [])


def test_back_ignores_foreign_referer(client):
    client.get("/")
    r = client.post("/register", {"email": "x"}, headers={"Referer": "https://evil.example/phish"})
    assert r.status == 303 and r.location == "/"


SIGNUP = {"name": "Pat", "email": "pat@example.com", "password": "hunter2hunter2", "password_confirmation": "hunter2hunter2"}


def _mode(mode):
    from srv.config import set_config
    set_config("auth.registration", mode)


def test_closed_registration(client):
    _mode("closed")
    try:
        assert client.get("/register").page["props"]["registration"] == "closed"
        client.get("/register")
        assert client.post("/register", SIGNUP).status == 403
        from app.models.user import User
        assert User.count() == 0
    finally:
        _mode("open")


def test_invite_only_registration(client):
    from app.models.invite import Invite
    from app.models.user import User
    _mode("invite")
    try:
        client.get("/register")
        r = client.post("/register", {**SIGNUP, "invite": "nope"}, headers={"Referer": "/register"})
        assert r.status == 303 and User.count() == 0
        assert "invite" in client.get("/register").page["props"]["errors"]

        code = Invite.make(max_uses=1).code
        assert client.post("/register", {**SIGNUP, "invite": code}).status == 303
        assert User.count() == 1

        # used up: a second person can't get in on it
        client.post("/logout")
        client.get("/register")
        client.post("/register", {**SIGNUP, "email": "sam@example.com", "invite": code}, headers={"Referer": "/register"})
        assert User.count() == 1
    finally:
        _mode("open")


def test_referral_links(client):
    from app.models.invite import Invite
    from app.models.user import User
    _mode("invite")
    try:
        host = User.create(name="Host", email="host@example.com", password="hunter2hunter2")
        code = Invite.referral(host).code
        assert Invite.referral(host).code == code  # one link per member, reused
        client.get("/register")
        client.post("/register", {**SIGNUP, "invite": code})
        assert User.where("email", "pat@example.com").first().invited_by == host.id
        page = client.get("/invite").page
        assert page["component"] == "Auth/Invite" and page["props"]["joined"] == 0
    finally:
        _mode("open")
    assert client.get("/invite").status == 404  # only exists in invite mode


def test_throttle_is_shared_through_the_database(client):
    from srv.db import connection as db
    from srv.http.middleware import _hit
    assert [_hit("t|1.2.3.4", 2, 60)[0] for _ in range(3)] == [True, True, False]
    assert db.scalar("SELECT hits FROM rate_limits WHERE key = 't|1.2.3.4'") == 3


def test_email_rule_is_fast_on_pathological_input():
    import time
    from srv.validation import check
    t = time.perf_counter()
    ok, _ = check("email", [], "a@" + "." * 200_000 + "@", "email", {})
    assert not ok and time.perf_counter() - t < 0.5


def test_signup_cannot_choose_its_own_hash():
    from app.models.user import User
    from srv.security import check_password
    fake = "scrypt$16384$1$131072$c2FsdHNhbHQ$ZGtkaw"
    u = User.create(name="X", email="x@example.com", password=fake)
    assert u.password != fake and check_password(fake, u.password)
    # and stored hashes with odd parameters are refused outright, not computed
    assert check_password("anything", fake) is False


def test_spoofed_forwarded_for_is_ignored_and_validated(client):
    from srv.config import set_config
    from srv.http.request import Request
    env = {"REQUEST_METHOD": "GET", "REMOTE_ADDR": "172.18.0.1", "HTTP_X_FORWARDED_FOR": "unknown"}
    set_config("app.trusted_proxies", ["private"])
    try:
        assert Request(dict(env)).ip == "172.18.0.1"  # junk header, falls back to the socket
        assert Request({**env, "HTTP_X_FORWARDED_FOR": "203.0.113.9"}).ip == "203.0.113.9"
        set_config("app.trusted_proxies", ["*"])
        assert Request({**env, "HTTP_X_FORWARDED_FOR": "203.0.113.9"}).ip == "172.18.0.1"
    finally:
        set_config("app.trusted_proxies", [])


def test_big_or_negative_bodies_are_refused(app):
    import io

    def call(length, body=b""):
        got = {}
        env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/login", "CONTENT_TYPE": "application/x-www-form-urlencoded",
               "CONTENT_LENGTH": str(length), "wsgi.input": io.BytesIO(body), "REMOTE_ADDR": "127.0.0.1"}
        app(env, lambda status, headers: got.setdefault("status", status))
        return int(got["status"].split()[0])

    assert call(2 * 1024 * 1024, b"x") == 413
    assert call(-1) == 400


def test_trailing_slash_redirect_keeps_the_query(client):
    r = client.get("/login/?next=1")
    assert r.status == 308 and r.headers["location"] == "/login?next=1"


def test_shell_placeholders_in_text_stay_literal(client):
    from srv.view import render
    from srv.http.request import Request
    from srv.view import current_request
    req = Request({"REQUEST_METHOD": "GET", "PATH_INFO": "/"})
    tok = current_request.set(req)
    try:
        body = render("Welcome", {}, head={"description": "MEANS {assets} AND {page}"}).body.decode()
    finally:
        current_request.reset(tok)
    assert "MEANS {assets} AND {page}" in body


def test_failed_logins_lock_the_attacker_not_the_owner(client):
    from app.models.user import User
    User.create(name="Own", email="own@example.com", password="hunter2hunter2")
    client.get("/login")
    for _ in range(11):
        client.post("/login", {"email": "own@example.com", "password": "nope"}, headers={"Referer": "/login"})
    assert client.post("/login", {"email": "own@example.com", "password": "nope"}).status == 429
    # the owner, from somewhere else, still gets in
    from srv.testing import TestClient
    owner = TestClient(client.app, ip="198.51.100.7")
    owner.get("/login")
    assert owner.post("/login", {"email": "own@example.com", "password": "hunter2hunter2"}).status == 303
