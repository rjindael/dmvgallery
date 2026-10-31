import os

import pytest

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("APP_KEY", "base64:dGVzdGluZy1rZXktdGVzdGluZy1rZXktdGVzdGluZzE=")
os.environ.setdefault("APP_DEBUG", "true")
os.environ["DB_DATABASE"] = os.environ.get("TEST_DB_DATABASE", "dmvgallery_test")
os.environ.pop("DATABASE_URL", None)

from srv.app import create_app  # noqa: E402
from srv.db import connection, migrator  # noqa: E402
from srv.testing import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def app():
    migrator.fresh()
    application = create_app()
    yield application
    connection.close()


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture(autouse=True)
def clean_tables(app):
    from srv.http.middleware import reset_throttle
    reset_throttle()
    yield
    tables = [r["tablename"] for r in connection.select(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'circus_migrations'"
    )]
    if tables:
        connection.execute("TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " RESTART IDENTITY CASCADE")
