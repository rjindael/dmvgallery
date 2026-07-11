import pytest

from srv.http.errors import ValidationError
from srv.security import check_password, hash_password, sign, unsign
from srv.validation import validate


def test_rules_and_casting():
    data = validate(
        {"age": "21", "ok": "on", "name": "x", "tags": ["a"]},
        {"age": "required|int|between:13,120", "ok": "bool", "name": "required|string|max:5", "tags": "array"},
    )
    assert data == {"age": 21, "ok": True, "name": "x", "tags": ["a"]}


def test_errors():
    with pytest.raises(ValidationError) as e:
        validate({"email": "nope", "pw": "a", "pw_confirmation": "b"}, {
            "email": "required|email", "pw": "required|min:8", "missing": "required",
        })
    assert set(e.value.errors) == {"email", "pw", "missing"}
    assert "8 characters" in e.value.errors["pw"][0]


def test_nullable():
    assert validate({"x": ""}, {"x": "nullable|int"}) == {"x": None}
    assert validate({}, {"x": "nullable|int"}) == {}


def test_passwords_and_signing():
    h = hash_password("secret")
    assert check_password("secret", h) and not check_password("Secret", h)
    t = sign({"a": 1})
    assert unsign(t) == {"a": 1}
    assert unsign(t[:-2] + "xx") is None
    assert unsign(sign("x", max_age=-1)) is None


def test_int_is_ascii_digits_only():
    for bad in ("1_000", "\u0661\u0662", "1.5", " "):
        with pytest.raises(ValidationError):
            validate({"n": bad}, {"n": "required|int"})


def test_size_rules_after_casting():
    assert validate({"n": "50"}, {"n": "min:10|int"}) == {"n": 50}


def test_regex_with_pipe():
    assert validate({"c": "cat"}, {"c": "required|regex:^(cat|dog)$"}) == {"c": "cat"}
    with pytest.raises(ValidationError):
        validate({"c": "cow"}, {"c": "required|regex:^(cat|dog)$"})
