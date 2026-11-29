"""
    client = TestClient(app)
    r = client.get("/plates", circus=True)
    assert r.status == 200 and r.page["component"] == "Plates/Index"
"""
import io
import json
from http.cookies import SimpleCookie
from urllib.parse import urlencode, urlsplit


class TestResponse:
    def __init__(self, status, headers, body):
        self.status = int(status.split()[0])
        self.headers = {}
        self.cookies = SimpleCookie()
        for k, v in headers:
            if k.lower() == "set-cookie":
                self.cookies.load(v)
            self.headers[k.lower()] = v
        self.body = body

    @property
    def text(self):
        return self.body.decode("utf-8")

    def json(self):
        return json.loads(self.body)

    @property
    def page(self):
        """Page object from either a circus json response or an html shell."""
        if self.headers.get("x-circus") == "true":
            return self.json()
        import html
        import re
        m = re.search(r'data-page="([^"]*)"', self.text)
        return json.loads(html.unescape(m.group(1))) if m else None

    @property
    def location(self):
        return self.headers.get("location")

    def __repr__(self):
        return f"<TestResponse {self.status}>"


class TestClient:
    __test__ = False

    def __init__(self, app, ip="127.0.0.1"):
        self.app = app
        self.cookies = {}
        self.csrf = None
        self.ip = ip

    def request(self, method, path, data=None, json_body=None, headers=None, circus=False, follow=False):
        parts = urlsplit(path)
        body = b""
        environ = {
            "REQUEST_METHOD": method.upper(),
            "PATH_INFO": parts.path or "/",
            "QUERY_STRING": parts.query,
            "SERVER_NAME": "testserver",
            "SERVER_PORT": "80",
            "REMOTE_ADDR": self.ip,
            "HTTP_HOST": "testserver",
            "wsgi.url_scheme": "http",
            "wsgi.errors": io.StringIO(),
        }
        if json_body is not None:
            body = json.dumps(json_body).encode()
            environ["CONTENT_TYPE"] = "application/json"
        elif data is not None:
            body = urlencode(data, doseq=True).encode()
            environ["CONTENT_TYPE"] = "application/x-www-form-urlencoded"
        environ["CONTENT_LENGTH"] = str(len(body))
        environ["wsgi.input"] = io.BytesIO(body)
        if self.cookies:
            environ["HTTP_COOKIE"] = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
        if circus:
            environ["HTTP_X_CIRCUS"] = "true"
        if method.upper() not in ("GET", "HEAD") and self.csrf:
            environ["HTTP_X_CSRF_TOKEN"] = self.csrf
        for k, v in (headers or {}).items():
            environ[f"HTTP_{k.upper().replace('-', '_')}"] = v

        captured = {}

        def start_response(status, headers, exc_info=None):
            captured["status"], captured["headers"] = status, headers

        chunks = self.app(environ, start_response)
        body = b"".join(chunks)
        r = TestResponse(captured["status"], captured["headers"], body)
        for name, morsel in r.cookies.items():
            if morsel.value == "" or morsel["max-age"] == "0":
                self.cookies.pop(name, None)
            else:
                self.cookies[name] = morsel.value
        try:
            page = r.page
            if page and page.get("props", {}).get("csrf_token"):
                self.csrf = page["props"]["csrf_token"]
        except (ValueError, UnicodeDecodeError):
            pass
        if follow and r.status in (301, 302, 303, 307, 308):
            return self.get(r.location, circus=circus, follow=True)
        return r

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, data=None, **kw):
        return self.request("POST", path, data=data, **kw)

    def put(self, path, data=None, **kw):
        return self.request("PUT", path, data=data, **kw)

    def patch(self, path, data=None, **kw):
        return self.request("PATCH", path, data=data, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)
