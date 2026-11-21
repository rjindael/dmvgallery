"""
Routing.

    router.get("/", home, name="home")
    router.get("/plates/{plate:int}", PlateController.show)     # function or method
    router.get("/users/{user}", (UserController, "show"))
    with router.group(prefix="/admin", middleware=["auth"], name="admin."):
        router.resource("posts", PostController)

Handler params annotated with a Model subclass are bound automatically:

    def show(request, plate: Plate): ...   # 404s if missing
"""
import inspect
import re
from contextlib import contextmanager
from urllib.parse import urlencode

import psycopg.errors

from srv.http.errors import HttpError

CONVERTERS = {
    "str": (r"[^/]+", str),
    "int": (r"\d+", int),
    "slug": (r"[a-zA-Z0-9_-]+", str),
    "path": (r".+", str),
    "uuid": (r"[0-9a-fA-F-]{36}", str),
    "alpha": (r"[a-zA-Z]+", str),
}

PARAM = re.compile(r"\{(\w+)(?::(\w+))?(\?)?\}")


class Route:
    def __init__(self, methods, path, handler, name=None, middleware=None, without=None):
        self.methods = set(methods)
        self.without = set(without or [])
        if "GET" in self.methods:
            self.methods.add("HEAD")
        self.path = path
        self.handler = handler
        self.name = name
        self.middleware = list(middleware or [])
        self.converters = {}
        self.regex = self._compile(path)
        self._signature = None
        self._bound = None

    def _compile(self, path):
        out, pos = "", 0
        for m in PARAM.finditer(path):
            out += re.escape(path[pos:m.start()])
            name, kind, optional = m.group(1), m.group(2) or "str", m.group(3)
            pattern, conv = CONVERTERS[kind]
            self.converters[name] = conv
            if optional and out.endswith("/"):
                out = out[:-1] + f"(?:/(?P<{name}>{pattern}))?"
            else:
                out += f"(?P<{name}>{pattern})" + ("?" if optional else "")
            pos = m.end()
        out += re.escape(path[pos:])
        return re.compile(f"^{out}$")

    def match(self, path):
        m = self.regex.match(path)
        if not m:
            return None
        params = {}
        for k, v in m.groupdict().items():
            if v is None:
                continue
            try:
                params[k] = self.converters[k](v)
            except ValueError:
                return None
        return params

    def url(self, **params):
        def sub(m):
            name = m.group(1)
            if name in params:
                return str(params.pop(name))
            if m.group(3):
                return ""
            raise KeyError(f"route {self.name!r} needs param {name!r}")
        path = PARAM.sub(sub, self.path)
        path = re.sub(r"/+$", "", path) or "/"
        if params:
            path += "?" + urlencode(params, doseq=True)
        return path

    def callable(self):
        h = self.handler
        if isinstance(h, tuple):
            cls, method = h
            return getattr(cls(), method)
        if inspect.isfunction(h) and "." in h.__qualname__ and "<locals>" not in h.__qualname__:
            # unbound method referenced like PlateController.show
            owner = getattr(inspect.getmodule(h), h.__qualname__.rsplit(".", 1)[0], None)
            if isinstance(owner, type):
                return getattr(owner(), h.__name__)
        return h

    def bindings(self, fn):
        """Which params are models, and which params the handler accepts. Worked out once, then
        published in one assignment so a second thread never sees it half built."""
        if self._bound is None:
            from srv.db.model import Model
            bindings, accepted, var_kw = {}, set(), False
            try:
                sig = inspect.signature(fn)
            except (TypeError, ValueError):
                sig = None
            if sig:
                for p in sig.parameters.values():
                    if p.kind == p.VAR_KEYWORD:
                        var_kw = True
                    accepted.add(p.name)
                    ann = p.annotation
                    if isinstance(ann, type) and issubclass(ann, Model):
                        bindings[p.name] = ann
            self._bound = (bindings, None if var_kw or not sig else accepted)
        return self._bound

    def call(self, request):
        fn = self.callable()
        bindings, accepts = self.bindings(fn)
        kwargs = {}
        for k, v in request.params.items():
            if accepts is not None and k not in accepts:
                continue
            model = bindings.get(k)
            if model:
                try:
                    kwargs[k] = model.query().find_or_fail(v)
                except psycopg.errors.DataError:  # /users/abc when ids are numbers: not found, not a crash
                    from srv.db.model import ModelNotFound
                    raise ModelNotFound(f"{model.__name__} {v!r}")
            else:
                kwargs[k] = v
        return fn(request, **kwargs)

    def __repr__(self):
        return f"<Route {','.join(sorted(self.methods))} {self.path}>"


class Router:
    def __init__(self):
        self.routes = []
        self.named = {}
        self._groups = []
        self.fallback_handler = None

    def _prefix(self):
        return "".join(g.get("prefix", "") for g in self._groups)

    def _name_prefix(self):
        return "".join(g.get("name", "") for g in self._groups)

    def _middleware(self):
        out = []
        for g in self._groups:
            out.extend(g.get("middleware", []))
        return out

    def _without(self):
        out = set()
        for g in self._groups:
            out |= set(g.get("without", []))
        return out

    def add(self, methods, path, handler, name=None, middleware=None, without=None):
        full = (self._prefix().rstrip("/") + "/" + path.lstrip("/")).rstrip("/") or "/"
        if path.endswith("/") and full != "/":
            full += "/"
        route = Route(
            [m.upper() for m in methods],
            full,
            handler,
            name=(self._name_prefix() + name) if name else None,
            middleware=self._middleware() + list(middleware or []),
            without=self._without() | set(without or []),
        )
        self.routes.append(route)
        if route.name:
            self.named[route.name] = route
        return route

    def get(self, path, handler, **kw):
        return self.add(["GET"], path, handler, **kw)

    def post(self, path, handler, **kw):
        return self.add(["POST"], path, handler, **kw)

    def put(self, path, handler, **kw):
        return self.add(["PUT"], path, handler, **kw)

    def patch(self, path, handler, **kw):
        return self.add(["PATCH"], path, handler, **kw)

    def delete(self, path, handler, **kw):
        return self.add(["DELETE"], path, handler, **kw)

    def any(self, path, handler, **kw):
        return self.add(["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], path, handler, **kw)

    def match_methods(self, methods, path, handler, **kw):
        return self.add(methods, path, handler, **kw)

    def view(self, path, component, props=None, **kw):
        from srv.view import render

        def handler(request):
            return render(component, props or {})
        return self.get(path, handler, **kw)

    def redirect(self, path, to, status=302):
        from srv.http.response import RedirectResponse
        return self.any(path, lambda request: RedirectResponse(to, status))

    def fallback(self, handler):
        self.fallback_handler = handler

    def resource(self, name, controller, only=None, except_=(), param=None, middleware=None):
        param = param or name.rstrip("s").replace("-", "_")
        actions = [
            ("index", ["GET"], f"/{name}"),
            ("create", ["GET"], f"/{name}/create"),
            ("store", ["POST"], f"/{name}"),
            ("show", ["GET"], f"/{name}/{{{param}}}"),
            ("edit", ["GET"], f"/{name}/{{{param}}}/edit"),
            ("update", ["PUT", "PATCH"], f"/{name}/{{{param}}}"),
            ("destroy", ["DELETE"], f"/{name}/{{{param}}}"),
        ]
        for action, methods, path in actions:
            if only and action not in only:
                continue
            if action in except_ or not hasattr(controller, action):
                continue
            self.add(methods, path, (controller, action), name=f"{name}.{action}", middleware=middleware)

    @contextmanager
    def group(self, prefix="", middleware=None, name="", without=None):
        """`without` drops global middleware by name, e.g. sessions on a stateless api."""
        self._groups.append({
            "prefix": prefix, "middleware": list(middleware or []), "name": name, "without": list(without or []),
        })
        try:
            yield self
        finally:
            self._groups.pop()

    def resolve(self, method, path):
        allowed = set()
        for route in self.routes:
            params = route.match(path)
            if params is None:
                continue
            if method in route.methods:
                return route, params
            allowed |= route.methods
        if allowed:
            raise HttpError(405, headers={"Allow": ", ".join(sorted(allowed))})
        stripped = path.rstrip("/")
        if path != "/" and path.endswith("/") and not stripped.startswith(("//", "/\\")) and "\\" not in stripped:
            try:
                route, _ = self.resolve(method, path.rstrip("/"))
                raise HttpError(308, headers={"Location": path.rstrip("/")})
            except HttpError as e:
                if e.status == 308:
                    raise
        raise HttpError(404)

    def url(self, name, **params):
        try:
            route = self.named[name]
        except KeyError:
            raise KeyError(f"no route named {name!r}")
        return route.url(**params)

    def clear(self):
        self.routes.clear()
        self.named.clear()


router = Router()


def url(name, **params):
    return router.url(name, **params)
