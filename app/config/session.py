from srv.config import env as _env

# "database" or "cookie"
driver = _env("SESSION_DRIVER", "database")
cookie = _env("SESSION_COOKIE", "circus_session")
# minutes
lifetime = _env("SESSION_LIFETIME", 120)
expire_on_close = False
# https-only cookies; on by default in production (browsers allow them on http://localhost too)
secure = _env("SESSION_SECURE_COOKIE", _env("APP_ENV", "production") == "production")
same_site = "Lax"

# path prefixes that skip csrf checks
csrf_except = ["/api/"]
