import json
import mimetypes
import os
from datetime import datetime, timedelta, timezone
from email.utils import formatdate
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path


def dumps(data):
    from srv.db.model import serialize
    return json.dumps(data, default=serialize, separators=(",", ":"), ensure_ascii=False)


class Response:
    def __init__(self, body=b"", status=200, headers=None, content_type="text/html; charset=utf-8"):
        self.status = status
        self.headers = {"Content-Type": content_type}
        self.headers.update(headers or {})
        self.cookies = SimpleCookie()
        self.body = body

    @property
    def body(self):
        return self._body

    @body.setter
    def body(self, value):
        self._body = value.encode("utf-8") if isinstance(value, str) else value

    def header(self, name, value):
        self.headers[name] = value
        return self

    def set_cookie(self, name, value, max_age=None, path="/", http_only=True, secure=False, same_site="Lax", domain=None):
        self.cookies[name] = value
        c = self.cookies[name]
        c["path"] = path
        if max_age is not None:
            c["max-age"] = int(max_age)
            expires = datetime.now(timezone.utc) + timedelta(seconds=int(max_age))
            c["expires"] = expires.strftime("%a, %d %b %Y %H:%M:%S GMT")
        if http_only:
            c["httponly"] = True
        if secure:
            c["secure"] = True
        if same_site:
            c["samesite"] = same_site
        if domain:
            c["domain"] = domain
        return self

    def delete_cookie(self, name, path="/"):
        return self.set_cookie(name, "", max_age=0, path=path)

    def status_line(self):
        try:
            phrase = HTTPStatus(self.status).phrase
        except ValueError:
            phrase = "Unknown"
        return f"{self.status} {phrase}"

    def header_list(self):
        headers = [(k, str(v)) for k, v in self.headers.items() if v is not None]
        for morsel in self.cookies.values():
            headers.append(("Set-Cookie", morsel.OutputString()))
        return headers

    def iterable(self):
        return [self.body]

    def __call__(self, environ, start_response):
        if "Content-Length" not in self.headers and isinstance(self._body, bytes):
            self.headers["Content-Length"] = str(len(self._body))
        start_response(self.status_line(), self.header_list())
        if environ.get("REQUEST_METHOD") == "HEAD":
            return [b""]
        return self.iterable()


class JsonResponse(Response):
    def __init__(self, data, status=200, headers=None):
        super().__init__(dumps(data), status, headers, "application/json")


class RedirectResponse(Response):
    def __init__(self, location, status=302, headers=None):
        super().__init__(b"", status, headers)
        self.headers["Location"] = location

    def with_(self, key, value):
        """Flash data onto the session for the next request."""
        self._flash = getattr(self, "_flash", {})
        self._flash[key] = value
        return self

    def with_errors(self, errors):
        return self.with_("errors", errors)


class FileResponse(Response):
    CHUNK = 64 * 1024

    def __init__(self, path, content_type=None, download_name=None, cache=None, headers=None):
        self.path = Path(path)
        guessed = content_type or mimetypes.guess_type(self.path.name)[0] or "application/octet-stream"
        if guessed.startswith("text/") or guessed in ("application/javascript", "application/json"):
            guessed += "; charset=utf-8"
        super().__init__(b"", 200, headers, guessed)
        st = os.stat(self.path)
        self.headers["Content-Length"] = str(st.st_size)
        self.headers["Last-Modified"] = formatdate(st.st_mtime, usegmt=True)
        self.headers["ETag"] = f'"{st.st_mtime_ns:x}-{st.st_size:x}"'
        if cache:
            self.headers["Cache-Control"] = cache
        if download_name:
            self.headers["Content-Disposition"] = f'attachment; filename="{download_name}"'

    def iterable(self):
        with open(self.path, "rb") as f:
            while chunk := f.read(self.CHUNK):
                yield chunk


class StreamResponse(Response):
    def __init__(self, chunks, status=200, content_type="text/plain; charset=utf-8", headers=None):
        super().__init__(b"", status, headers, content_type)
        self.chunks = chunks

    def iterable(self):
        for c in self.chunks:
            yield c.encode("utf-8") if isinstance(c, str) else c


def redirect(location, status=302):
    return RedirectResponse(location, status)


def back(request, fallback="/"):
    return RedirectResponse(request.safe_referer() or fallback, 303)


def json_response(data, status=200):
    return JsonResponse(data, status)


def to_response(value):
    if isinstance(value, Response):
        return value
    if value is None:
        return Response(b"", 204)
    if isinstance(value, (str, bytes)):
        return Response(value)
    if isinstance(value, tuple) and len(value) == 2 and isinstance(value[1], int):
        r = to_response(value[0])
        r.status = value[1]
        return r
    return JsonResponse(value)
