from srv.http.router import Router


def test_home_renders_shell(client):
    r = client.get("/")
    assert r.status == 200
    assert 'id="app"' in r.text
    assert r.page["component"] == "Home"
    assert "csrf_token" in r.page["props"]
    assert "circus_session" in client.cookies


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
