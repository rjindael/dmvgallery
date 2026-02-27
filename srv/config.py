"""
Environment and configuration loading.

Config lives in app/config/*.py as plain modules. Every public top-level name
in a module is reachable as `config("module.key")`.
"""
import importlib
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "app"

_loaded = False
_cache = {}


def load_env(path=None):
    global _loaded
    if _loaded and path is None:
        return
    load_dotenv(path or ROOT / ".env", override=False)
    _loaded = True


def env(key, default=None):
    load_env()
    value = os.environ.get(key)
    if value is None:
        return default

    lowered = value.strip().lower()
    if lowered in ("true", "(true)", "yes", "on"):
        return True
    if lowered in ("false", "(false)", "no", "off"):
        return False
    if lowered in ("null", "(null)", "none"):
        return None
    if isinstance(default, int) and not isinstance(default, bool):
        try:
            return int(value)
        except ValueError:
            return default
    if isinstance(default, float):
        try:
            return float(value)
        except ValueError:
            return default
    return value


def _module(name):
    if name not in _cache:
        try:
            mod = importlib.import_module(f"app.config.{name}")
        except ModuleNotFoundError as e:
            if e.name != f"app.config.{name}":
                raise
            mod = None
        _cache[name] = {
            k: v for k, v in vars(mod).items() if not k.startswith("_")
        } if mod else {}
    return _cache[name]


def config(key, default=None):
    """config("app.name") -> value of `name` in app/config/app.py"""
    module, _, rest = key.partition(".")
    value = _module(module)
    if not rest:
        return value or default
    for part in rest.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        else:
            return default
    return value


def set_config(key, value):
    module, _, rest = key.partition(".")
    target = _module(module)
    parts = rest.split(".")
    for part in parts[:-1]:
        target = target.setdefault(part, {})
    target[parts[-1]] = value


def reset():
    _cache.clear()
