"""
    data = request.validate({
        "email": "required|email|unique:users,email",
        "password": "required|string|min:8|confirmed",
        "age": "nullable|int|between:13,120",
    })

Returns only the validated keys, with int/float/bool rules casting values.
Raises ValidationError({"field": ["message", ...]}).
"""
import re
from datetime import date

from srv.http.errors import ValidationError

# bounded pieces, no nested repeats: a long run of dots can't make it backtrack
EMAIL = re.compile(r"[^@\s]{1,64}@(?:[^@\s.]{1,63}\.)+[^@\s.]{1,63}")
URL = re.compile(r"^https?://[^\s/$.?#].[^\s]*$", re.I)

MESSAGES = {
    "required": "The {field} field is required.",
    "string": "The {field} must be text.",
    "int": "The {field} must be a whole number.",
    "numeric": "The {field} must be a number.",
    "bool": "The {field} must be true or false.",
    "email": "The {field} must be a valid email address.",
    "url": "The {field} must be a valid URL.",
    "min": "The {field} must be at least {0}{unit}.",
    "max": "The {field} may not be more than {0}{unit}.",
    "between": "The {field} must be between {0} and {1}{unit}.",
    "in": "The selected {field} is invalid.",
    "regex": "The {field} format is invalid.",
    "confirmed": "The {field} confirmation does not match.",
    "same": "The {field} must match {0}.",
    "unique": "That {field} is already taken.",
    "exists": "The selected {field} does not exist.",
    "date": "The {field} must be a date (YYYY-MM-DD).",
    "alpha_num": "The {field} may only contain letters and numbers.",
    "slug": "The {field} may only contain letters, numbers, dashes and underscores.",
    "array": "The {field} must be a list.",
    "accepted": "The {field} must be accepted.",
}


def _label(field):
    return field.replace("_", " ")


TYPE_RULES = ("int", "integer", "numeric", "bool", "boolean", "string", "array", "date")
INT = re.compile(r"[+-]?[0-9]+")


def _split(rules):
    # regex: swallows the rest of the string so patterns can contain |
    head, sep, pattern = rules.partition("regex:")
    parts = [r for r in head.split("|") if r]
    if sep:
        parts.append("regex:" + pattern)
    return parts


def _parse(rules):
    if isinstance(rules, str):
        rules = _split(rules)
    out = []
    for r in rules:
        if callable(r):
            out.append((r, []))
            continue
        name, _, args = r.partition(":")
        if name == "regex":
            out.append((name, [args]))
        else:
            out.append((name, args.split(",") if args else []))
    # cast first, so min/max compare numbers instead of string lengths
    out.sort(key=lambda r: 0 if r[0] in TYPE_RULES else 1)
    return out


def _size(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value, ""
    if isinstance(value, (list, dict)):
        return len(value), " items"
    return len(str(value)), " characters"


def _empty(value):
    return value is None or (isinstance(value, str) and value.strip() == "") or value == []


def check(name, args, value, field, data):
    """Returns (ok, value). value may come back cast."""
    if name == "string":
        return isinstance(value, str), value
    if name in ("int", "integer"):
        if isinstance(value, bool):
            return False, value
        if isinstance(value, int):
            return True, value
        text = str(value).strip()
        if not INT.fullmatch(text):
            return False, value
        return True, int(text)
    if name == "numeric":
        try:
            return True, float(value)
        except (TypeError, ValueError):
            return False, value
    if name in ("bool", "boolean"):
        if isinstance(value, bool):
            return True, value
        s = str(value).lower()
        if s in ("1", "true", "on", "yes"):
            return True, True
        if s in ("0", "false", "off", "no"):
            return True, False
        return False, value
    if name == "email":
        s = str(value).strip()
        return len(s) <= 254 and bool(EMAIL.fullmatch(s)), s
    if name == "url":
        return bool(URL.match(str(value))), value
    if name in ("min", "max", "between"):
        size, _ = _size(value)
        lo = float(args[0])
        if name == "min":
            return size >= lo, value
        if name == "max":
            return size <= lo, value
        return lo <= size <= float(args[1]), value
    if name == "in":
        return str(value) in args, value
    if name == "regex":
        return bool(re.search(args[0], str(value))), value
    if name == "confirmed":
        return data.get(f"{field}_confirmation") == value, value
    if name == "same":
        return data.get(args[0]) == value, value
    if name == "date":
        try:
            return True, date.fromisoformat(str(value))
        except ValueError:
            return False, value
    if name == "alpha_num":
        return str(value).isalnum(), value
    if name == "slug":
        return bool(re.fullmatch(r"[a-zA-Z0-9_-]+", str(value))), value
    if name == "array":
        return isinstance(value, list), value
    if name == "accepted":
        return str(value).lower() in ("1", "true", "on", "yes"), value
    if name in ("unique", "exists"):
        from srv.db.query import Query
        table = args[0]
        column = args[1] if len(args) > 1 and args[1] else field
        q = Query(table).where(column, value)
        if name == "unique" and len(args) > 2:
            q.where(args[3] if len(args) > 3 else "id", "!=", args[2])
        found = q.exists()
        return (not found if name == "unique" else found), value
    raise KeyError(f"unknown validation rule {name!r}")


def validate(data, rules, messages=None):
    messages = messages or {}
    errors, clean = {}, {}
    for field, spec in rules.items():
        parsed = _parse(spec)
        names = [n for n, _ in parsed if isinstance(n, str)]
        value = data.get(field)

        if _empty(value):
            if "required" in names:
                errors.setdefault(field, []).append(
                    messages.get(f"{field}.required") or MESSAGES["required"].format(field=_label(field))
                )
            elif "nullable" in names or "sometimes" in names:
                if field in data:
                    clean[field] = None
            continue

        for name, args in parsed:
            if name in ("required", "nullable", "sometimes"):
                continue
            if callable(name):
                result = name(value)
                if isinstance(result, str):
                    errors.setdefault(field, []).append(result)
                    break
                continue
            ok, value = check(name, args, value, field, data)
            if not ok:
                _, unit = _size(value)
                template = messages.get(f"{field}.{name}") or MESSAGES.get(name, "The {field} is invalid.")
                unit = unit if name in ("min", "max", "between") else ""
                errors.setdefault(field, []).append(template.format(*args, field=_label(field), unit=unit))
                break
        else:
            clean[field] = value

    if errors:
        raise ValidationError(errors)
    return clean
