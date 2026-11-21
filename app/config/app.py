from srv.config import env as _env

name = _env("APP_NAME", "DMV Gallery")
env = _env("APP_ENV", "production")
debug = _env("APP_DEBUG", False)
key = _env("APP_KEY")
url = _env("APP_URL", "http://localhost:8000")
log_level = _env("LOG_LEVEL", "INFO")

# run on every request, in order
middleware = ["security_headers", "session", "user", "csrf"]

# the json api is public
cors_origins = ["*"]

# who may set X-Forwarded-For/Proto/Host: your reverse proxy's address, cidr ranges,
# or "private" for anything on loopback or a private network (a proxy or tunnel on the same box)
trusted_proxies = [p.strip() for p in (_env("TRUSTED_PROXIES") or "").split(",") if p.strip()]

# where rate limit counters live: "database" (shared by every worker and server) or "memory" (one process)
throttle_store = _env("THROTTLE_STORE", "database")

# biggest request body accepted, in bytes. raise it for upload routes that need it
max_body = _env("MAX_BODY", 1024 * 1024)
