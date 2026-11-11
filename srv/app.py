import html
import importlib
import logging
import mimetypes
import time
import traceback

from srv.config import APP, config, load_env
from srv.db.model import ModelNotFound
from srv.http import middleware as mw
from srv.http.errors import HttpError, ValidationError
from srv.http.request import Request
from srv.http.response import FileResponse, JsonResponse, RedirectResponse, Response
from srv.http.router import router
from srv.view import current_request, render

log = logging.getLogger("circus")

DEFAULT_MIDDLEWARE = ["security_headers", "session", "user", "csrf"]


class Application:
    def __init__(self, routes="app.routes"):
        load_env()
        logging.basicConfig(
            level=config("app.log_level", "INFO"),
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
        self.router = router
        # debug pages show source and sql; never in production, whatever APP_DEBUG says
        self.debug = bool(config("app.debug", False)) and config("app.env", "production") != "production"
        if config("app.debug", False) and not self.debug:
            log.warning("APP_DEBUG is on but APP_ENV is production; debug pages stay off")
        self.static_root = (APP / "static").resolve()
        self._middleware_registry = {}
        self._load_app_middleware()
        if routes:
            importlib.import_module(routes)
        self.global_names = list(config("app.middleware", DEFAULT_MIDDLEWARE))
        self.global_middleware = [mw.resolve(m, self._middleware_registry) for m in self.global_names]

    def _load_app_middleware(self):
        try:
            mod = importlib.import_module("app.middleware")
        except ModuleNotFoundError as e:
            if e.name != "app.middleware":
                raise
            return
        self._middleware_registry = getattr(mod, "middleware", {})

    # static

    def serve_static(self, request):
        rel = request.path[len("/static/"):]
        target = (self.static_root / rel).resolve()
        if not target.is_relative_to(self.static_root) or not target.is_file() or target.name == "hot":
            return None
        immutable = rel.startswith("build/assets/")
        cache = "public, max-age=31536000, immutable" if immutable else "public, max-age=3600"
        response = FileResponse(target, cache=cache)
        if request.headers_get("if-none-match") == response.headers["ETag"]:
            return Response(b"", 304, {"ETag": response.headers["ETag"], "Cache-Control": cache})
        return response

    # errors

    def handle_error(self, request, exc):
        if isinstance(exc, ValidationError):
            if request.wants_json or request.method == "GET":
                return JsonResponse({"message": "The given data was invalid.", "errors": exc.errors}, 422)
            response = RedirectResponse(request.safe_referer() or "/", 303)
            response.with_errors({k: v[0] for k, v in exc.errors.items()})
            # what gets put back in the form: short, no NULs (postgres jsonb refuses them), no secrets
            old = {}
            for k, v in list(request.input().items())[:50]:
                if "password" in k or k == "_token" or not isinstance(v, str):
                    continue
                old[k[:100]] = v[:2000].replace("\x00", "")
            response.with_("old", old)
            return response

        if isinstance(exc, ModelNotFound):
            exc = HttpError(404)

        if isinstance(exc, HttpError):
            if 300 <= exc.status < 400 and "Location" in exc.headers:
                return Response(b"", exc.status, exc.headers)
            if request.wants_json:
                return JsonResponse({"message": exc.message}, exc.status, exc.headers)
            response = self.error_page(request, exc.status, exc.message)
            response.headers.update(exc.headers)
            return response

        log.exception("unhandled error on %s %s", request.method, request.path)
        if request.wants_json:
            body = {"message": "Server Error"}
            if self.debug:
                body["exception"] = repr(exc)
                body["trace"] = traceback.format_exc().splitlines()
            return JsonResponse(body, 500)
        if self.debug:
            return self.debug_page(exc)
        return self.error_page(request, 500, "Server Error")

    def error_page(self, request, status, message):
        if (APP / "ui" / "pages" / "Error.svelte").exists():
            try:
                return render("Error", {"status": status, "message": message}, status=status, title=str(status))
            except Exception:
                log.exception("error page failed to render")
        body = (
            "<!DOCTYPE html><title>{0}</title>"
            "<body style=\"font-family:system-ui;display:grid;place-items:center;height:90vh;color:#444\">"
            "<div style=\"text-align:center\"><h1 style=\"font-size:4rem;margin:0\">{0}</h1><p>{1}</p></div>"
        ).format(status, html.escape(message))
        return Response(body, status)

    def debug_page(self, exc):
        tb = html.escape("".join(traceback.format_exception(exc)))
        body = (
            "<!DOCTYPE html><title>Error</title><body style=\"font-family:system-ui;margin:2rem;background:#fff8f6\">"
            f"<h1 style=\"color:#c0392b\">{html.escape(type(exc).__name__)}</h1>"
            f"<p style=\"font-size:1.2rem\">{html.escape(str(exc))}</p>"
            f"<pre style=\"background:#1e1e1e;color:#eee;padding:1rem;overflow:auto;border-radius:6px\">{tb}</pre>"
        )
        return Response(body, 500)

    # dispatch

    def handle(self, request):
        try:
            route, params = self.router.resolve(request.method, request.path)
        except HttpError as e:
            if e.status == 404 and self.router.fallback_handler:
                route, params = None, {}
            else:
                if e.status == 308 and request.query_string:
                    # /things/?page=2 goes to /things?page=2, not /things
                    e.headers["Location"] += "?" + request.query_string
                route = e

        if isinstance(route, HttpError):
            exc = route

            def handler(req):
                raise exc
            stack = self.global_middleware
        elif route is None:
            handler = self.router.fallback_handler
            stack = self.global_middleware
        else:
            request.route = route
            request.params = params
            handler = route.call
            base = self.global_middleware
            if route.without:
                base = [m for n, m in zip(self.global_names, base) if n not in route.without]
            stack = base + [mw.resolve(m, self._middleware_registry) for m in route.middleware]

        response = mw.pipeline(stack, handler, self.handle_error)(request)
        # fetch replays PUT/PATCH/DELETE on a 302, which is never what a redirect after a form means
        if response.status == 302 and request.is_circus and request.method in ("PUT", "PATCH", "DELETE"):
            response.status = 303
        return response

    def __call__(self, environ, start_response):
        start = time.perf_counter()
        request = None
        try:
            request = Request(environ)
            if request.path.startswith("/static/") and request.method in ("GET", "HEAD"):
                response = self.serve_static(request) or Response(b"Not Found", 404, content_type="text/plain")
            else:
                token = current_request.set(request)
                try:
                    response = self.handle(request)
                finally:
                    current_request.reset(token)
        except HttpError as e:
            # bad length, body too big: the client's fault, not a crash
            response = Response(e.message.encode() if e.message else b"", e.status, e.headers, content_type="text/plain")
        except Exception as e:
            log.exception("request failed before routing")
            response = self.debug_page(e) if self.debug else Response(b"Server Error", 500, content_type="text/plain")
        if request is not None and not request.path.startswith("/static/"):
            ms = (time.perf_counter() - start) * 1000
            log.info("%s %s %s %.1fms", request.method, request.url, response.status, ms)
        return response(environ, start_response)


mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("image/avif", ".avif")


def create_app(**kw):
    return Application(**kw)
