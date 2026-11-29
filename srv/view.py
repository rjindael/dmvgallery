"""
Svelte views.

Controllers return render("Plates/Show", {"plate": plate}). The first visit
gets a full HTML page with the props embedded; after that the client runtime
(srv/ui) navigates with fetch and only asks for JSON. Same idea as Inertia.

Props can be callables, which are only evaluated when actually sent. Partial
reloads (router.reload({only: ["stats"]})) skip the rest entirely.
"""
import contextvars
import hashlib
import html
import json
import re
import time
from functools import lru_cache

from srv.config import APP, config
from srv.http.response import JsonResponse, Response, dumps

UI = APP / "ui"
STATIC = APP / "static"
BUILD = STATIC / "build"
HOT = STATIC / "hot"
MANIFEST = BUILD / ".vite" / "manifest.json"
ENTRY = "app.js"

current_request = contextvars.ContextVar("circus_request", default=None)
_shared = []


def share(fn):
    """Register fn(request) -> dict merged into every page's props."""
    _shared.append(fn)
    return fn


class Lazy:
    """Only resolved when explicitly requested by a partial reload."""

    def __init__(self, fn):
        self.fn = fn


def lazy(fn):
    return Lazy(fn)


_hot = {"at": 0.0, "url": None}


def _hot_url():
    # the dev server's hot file, looked at no more than every couple of seconds
    now = time.monotonic()
    if now - _hot["at"] > 2:
        try:
            _hot["url"] = HOT.read_text().strip() or None
        except OSError:
            _hot["url"] = None
        _hot["at"] = now
    return _hot["url"]


@lru_cache(maxsize=1)
def _manifest_cached(mtime):
    return json.loads(MANIFEST.read_text())


def manifest():
    try:
        return _manifest_cached(MANIFEST.stat().st_mtime)
    except FileNotFoundError:
        return None


@lru_cache(maxsize=1)
def _version_cached(mtime):
    return hashlib.md5(MANIFEST.read_bytes()).hexdigest()[:12]


def version():
    if _hot_url():
        return "dev"
    try:
        return _version_cached(MANIFEST.stat().st_mtime)
    except FileNotFoundError:
        return "none"


def assets(entry=ENTRY):
    hot = _hot_url()
    if hot:
        return (
            f'<script type="module" src="{hot}/@vite/client"></script>\n'
            f'    <script type="module" src="{hot}/{entry}"></script>'
        )
    m = manifest()
    if not m or entry not in m:
        return "<!-- assets not built: run `bun run build` or `bun run dev` -->"

    tags, css, seen = [], [], set()

    def walk(key):
        if key in seen or key not in m:
            return
        seen.add(key)
        chunk = m[key]
        for c in chunk.get("css", []):
            if c not in css:
                css.append(c)
        for imp in chunk.get("imports", []):
            walk(imp)
            if imp in m:
                tags.append(f'<link rel="modulepreload" href="/static/build/{m[imp]["file"]}">')

    walk(entry)
    out = [f'<link rel="stylesheet" href="/static/build/{c}">' for c in css]
    out += tags
    out.append(f'<script type="module" src="/static/build/{m[entry]["file"]}"></script>')
    return "\n    ".join(out)


def _resolve(value):
    if isinstance(value, Lazy):
        return value.fn()
    if callable(value) and not isinstance(value, type):
        return value()
    return value


def shared_props(request):
    from srv.auth import public_user
    props = {
        "app": {"name": config("app.name", "Circus"), "env": config("app.env", "production")},
        "auth": {"user": (lambda: public_user(request.user)) if request and request.user else None},
        "flash": {},
        "errors": {},
    }
    if request is not None and request.session is not None:
        flashed = request.session.flashed()
        props["flash"] = {k: v for k, v in flashed.items() if k not in ("errors", "old")}
        props["errors"] = flashed.get("errors", {})
        props["csrf_token"] = request.csrf_token
    for fn in _shared:
        props.update(fn(request) or {})
    return props


def _head_html(head):
    if not head:
        return ""
    lines = []
    esc = lambda v: html.escape(str(v), quote=True)
    if head.get("description"):
        lines.append(f'<meta name="description" content="{esc(head["description"])}">')
        lines.append(f'<meta property="og:description" content="{esc(head["description"])}">')
    if head.get("title"):
        lines.append(f'<meta property="og:title" content="{esc(head["title"])}">')
    if head.get("image"):
        lines.append(f'<meta property="og:image" content="{esc(head["image"])}">')
        lines.append('<meta name="twitter:card" content="summary_large_image">')
    if head.get("url"):
        lines.append(f'<link rel="canonical" href="{esc(head["url"])}">')
    for extra in head.get("meta", []):
        attrs = " ".join(f'{k}="{esc(v)}"' for k, v in extra.items())
        lines.append(f"<meta {attrs}>")
    return "\n    ".join(lines)


SHELL = """<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    {head}
    {assets}
  </head>
  <body>
    <div id="app" data-page="{page}"></div>
  </body>
</html>
"""


@lru_cache(maxsize=2)
def _shell_cached(path, mtime):
    return path.read_text()


def _shell():
    custom = UI / "app.html"
    try:
        return _shell_cached(custom, custom.stat().st_mtime)
    except FileNotFoundError:
        return SHELL


def page_object(request, component, props):
    merged = {**shared_props(request), **props}
    partial = request.headers_get("x-circus-partial-data") if request else None
    only = None
    if partial and request.headers_get("x-circus-partial-component") == component:
        only = {k.strip() for k in partial.split(",") if k.strip()}

    out = {}
    for k, v in merged.items():
        if only is not None and k not in only:
            continue
        if only is None and isinstance(v, Lazy):
            continue
        out[k] = _resolve(v)
    if isinstance(out.get("auth"), dict):
        out["auth"] = {k: _resolve(v) for k, v in out["auth"].items()}
    return {
        "component": component,
        "props": out,
        "url": request.url if request else "/",
        "version": version(),
    }


def render(component, props=None, status=200, head=None, title=None):
    request = current_request.get()
    if request is not None and request.is_circus and request.method == "GET":
        sent = request.headers_get("x-circus-version")
        if sent and sent != version():
            # assets changed under the client, make it do a hard reload
            return Response(b"", 409, {"X-Circus-Location": request.url})
    page = page_object(request, component, props or {})
    head = dict(head or {})
    if title:
        head.setdefault("title", title)
    page["head"] = head

    if request is not None and request.is_circus:
        r = JsonResponse(page, status)
        r.headers["X-Circus"] = "true"
        r.headers["Vary"] = "X-Circus"
        return r

    app_name = config("app.name", "Circus")
    full_title = f"{head['title']} · {app_name}" if head.get("title") and head["title"] != app_name else app_name
    # one pass over the template only: a {page} or {assets} inside a record's text stays literal
    parts = {
        "title": html.escape(full_title),
        "head": _head_html(head),
        "assets": assets(),
        "page": html.escape(dumps(page), quote=True),
    }
    body = re.sub(r"\{(title|head|assets|page)\}", lambda m: parts[m.group(1)], _shell())
    r = Response(body, status)
    r.headers["Vary"] = "X-Circus"
    return r


def location(url):
    """Force a full page visit (e.g. to an external site) from a circus request."""
    request = current_request.get()
    if request is not None and request.is_circus:
        return Response(b"", 409, {"X-Circus-Location": url})
    from srv.http.response import RedirectResponse
    return RedirectResponse(url)
