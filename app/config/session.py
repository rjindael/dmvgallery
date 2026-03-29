from srv.config import env as _env

# "database" or "cookie"
driver = _env("SESSION_DRIVER", "database")
cookie = _env("SESSION_COOKIE", "circus_session")
# minutes
lifetime = _env("SESSION_LIFETIME", 120)
expire_on_close = False
secure = _env("SESSION_SECURE_COOKIE", False)
same_site = "Lax"

# path prefixes that skip csrf checks
csrf_except = ["/api/"]
