import json
from email.parser import BytesParser
from email.policy import HTTP
from http.cookies import SimpleCookie
from urllib.parse import parse_qs

from srv.http.errors import HttpError

MAX_BODY = 32 * 1024 * 1024


class UploadedFile:
    def __init__(self, filename, content_type, data):
        self.filename = filename
        self.content_type = content_type
        self.data = data

    @property
    def size(self):
        return len(self.data)

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self.data)


def _flatten(parsed):
    return {k: v[0] if len(v) == 1 else v for k, v in parsed.items()}


class Request:
    def __init__(self, environ):
        self.environ = environ
        self.method = environ.get("REQUEST_METHOD", "GET").upper()
        self.path = environ.get("PATH_INFO", "/") or "/"
        self.query_string = environ.get("QUERY_STRING", "")
        self.params = {}
        self.route = None
        self.session = None
        self.user = None
        self.state = {}
        self._body = None
        self._form = None
        self._files = None
        self._json = None
        self._cookies = None

        if self.method == "POST":
            override = self.headers_get("x-http-method-override") or self.form.get("_method")
            if isinstance(override, str) and override.upper() in ("PUT", "PATCH", "DELETE"):
                self.method = override.upper()

    def headers_get(self, name, default=None):
        key = name.upper().replace("-", "_")
        if key in ("CONTENT_TYPE", "CONTENT_LENGTH"):
            return self.environ.get(key, default)
        return self.environ.get(f"HTTP_{key}", default)

    @property
    def headers(self):
        out = {}
        for k, v in self.environ.items():
            if k.startswith("HTTP_"):
                out[k[5:].replace("_", "-").lower()] = v
        for k in ("CONTENT_TYPE", "CONTENT_LENGTH"):
            if k in self.environ:
                out[k.replace("_", "-").lower()] = self.environ[k]
        return out

    @property
    def content_type(self):
        return (self.environ.get("CONTENT_TYPE") or "").split(";")[0].strip().lower()

    @property
    def query(self):
        return _flatten(parse_qs(self.query_string, keep_blank_values=True))

    @property
    def url(self):
        return self.path + (f"?{self.query_string}" if self.query_string else "")

    @property
    def from_trusted_proxy(self):
        """X-Forwarded-* only counts when the connection comes from a proxy we know about."""
        from srv.config import config
        trusted = config("app.trusted_proxies", [])
        return "*" in trusted or self.environ.get("REMOTE_ADDR") in trusted

    def _forwarded(self, name):
        return self.headers_get(name) if self.from_trusted_proxy else None

    @property
    def scheme(self):
        forwarded = self._forwarded("x-forwarded-proto")
        return forwarded.split(",")[0].strip() if forwarded else self.environ.get("wsgi.url_scheme", "http")

    @property
    def host(self):
        return self._forwarded("x-forwarded-host") or self.headers_get("host") or self.environ.get("SERVER_NAME", "")

    @property
    def full_url(self):
        return f"{self.scheme}://{self.host}{self.url}"

    @property
    def ip(self):
        forwarded = self._forwarded("x-forwarded-for")
        if forwarded:
            # the closest hop is the one our proxy appended
            return forwarded.split(",")[-1].strip()
        return self.environ.get("REMOTE_ADDR")

    @property
    def is_secure(self):
        return self.scheme == "https"

    @property
    def body(self):
        if self._body is None:
            try:
                length = int(self.environ.get("CONTENT_LENGTH") or 0)
            except ValueError:
                length = 0
            if length > MAX_BODY:
                raise HttpError(413)
            stream = self.environ.get("wsgi.input")
            self._body = stream.read(length) if stream and length else b""
        return self._body

    @property
    def form(self):
        if self._form is None:
            self._form, self._files = {}, {}
            if self.content_type == "application/x-www-form-urlencoded":
                self._form = _flatten(parse_qs(self.body.decode("utf-8", "replace"), keep_blank_values=True))
            elif self.content_type == "multipart/form-data":
                self._parse_multipart()
        return self._form

    @property
    def files(self):
        self.form
        return self._files

    def _parse_multipart(self):
        header = f"Content-Type: {self.environ.get('CONTENT_TYPE')}\r\n\r\n".encode()
        msg = BytesParser(policy=HTTP).parsebytes(header + self.body)
        for part in msg.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if not name:
                continue
            filename = part.get_filename()
            payload = part.get_payload(decode=True) or b""
            if filename is not None:
                self._files[name] = UploadedFile(filename, part.get_content_type(), payload)
            else:
                value = payload.decode(part.get_content_charset() or "utf-8", "replace")
                if name in self._form:
                    prev = self._form[name]
                    self._form[name] = (prev if isinstance(prev, list) else [prev]) + [value]
                else:
                    self._form[name] = value

    @property
    def json(self):
        if self._json is None:
            if self.content_type != "application/json" or not self.body:
                self._json = {}
            else:
                try:
                    self._json = json.loads(self.body)
                except ValueError:
                    raise HttpError(400, "invalid json")
        return self._json

    def input(self, key=None, default=None):
        data = {**self.query, **self.form}
        if isinstance(self.json, dict):
            data.update(self.json)
        if key is None:
            return data
        return data.get(key, default)

    def only(self, *keys):
        data = self.input()
        return {k: data[k] for k in keys if k in data}

    def int(self, key, default=0, min=None, max=None):
        try:
            value = int(self.input(key, default))
        except (TypeError, ValueError):
            value = default
        if min is not None:
            value = value if value >= min else min
        if max is not None:
            value = value if value <= max else max
        return value

    @property
    def cookies(self):
        if self._cookies is None:
            jar = SimpleCookie()
            try:
                jar.load(self.environ.get("HTTP_COOKIE", ""))
            except Exception:
                pass
            self._cookies = {k: m.value for k, m in jar.items()}
        return self._cookies

    @property
    def is_circus(self):
        """True for client-side navigations from the Svelte runtime."""
        return self.headers_get("x-circus") == "true"

    @property
    def wants_json(self):
        accept = self.headers_get("accept", "")
        return not self.is_circus and ("application/json" in accept or self.path.startswith("/api/"))

    @property
    def referer(self):
        return self.headers_get("referer")

    def safe_referer(self):
        """The referer as a local path, or None if it points at another site."""
        from urllib.parse import urlsplit
        ref = self.referer
        if not ref:
            return None
        parts = urlsplit(ref)
        if parts.netloc and parts.netloc != self.host:
            return None
        path = parts.path or "/"
        if not path.startswith("/") or path.startswith("//") or "\\" in path:
            return None
        return path + (f"?{parts.query}" if parts.query else "")

    def paginate(self, query, per_page=15, max_per_page=100, name="page"):
        """query.paginate() with ?page= (and ?per_page=) read off the request, clamped."""
        page = self.int(name, 1, min=1)
        size = self.int("per_page", per_page, min=1, max=max_per_page)
        if isinstance(query, (list, tuple)):
            from srv.db.query import Paginator
            return Paginator.from_list(query, page, size)
        return query.paginate(page, size)

    def validate(self, rules, messages=None):
        from srv.validation import validate
        return validate(self.input(), rules, messages)
