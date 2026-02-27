from srv.config import env as _env

url = _env("DATABASE_URL")
host = _env("DB_HOST", "localhost")
port = _env("DB_PORT", 5432)
database = _env("DB_DATABASE", "circus")
username = _env("DB_USERNAME", "circus")
password = _env("DB_PASSWORD", "")

pool_min = _env("DB_POOL_MIN", 1)
pool_max = _env("DB_POOL_MAX", 10)

# milliseconds, 0 to disable
statement_timeout = _env("DB_STATEMENT_TIMEOUT", 30000)
slow_query_ms = _env("DB_SLOW_QUERY_MS", 500)
