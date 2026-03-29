from srv.config import env as _env

# "database" or "memory"
driver = _env("CACHE_DRIVER", "database")
# seconds a value may live in the per-process cache in front of the db
local_ttl = 10
