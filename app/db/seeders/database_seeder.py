from app.models.user import User


def run():
    User.query().first_or_create({"email": "test@example.com"}, {"name": "Test User", "password": "password"})
