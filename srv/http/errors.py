from http import HTTPStatus


class HttpError(Exception):
    def __init__(self, status=500, message=None, headers=None):
        self.status = status
        self.message = message or HTTPStatus(status).phrase
        self.headers = headers or {}
        super().__init__(self.message)


class ValidationError(Exception):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("validation failed")


def abort(status, message=None):
    raise HttpError(status, message)


def abort_if(condition, status, message=None):
    if condition:
        raise HttpError(status, message)
