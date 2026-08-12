from app.models.user import User
from srv import auth
from srv.http.errors import ValidationError
from srv.http.response import redirect
from srv.view import render


class AuthController:
    def login_form(self, request):
        return render("Auth/Login", title="Sign in")

    def login(self, request):
        data = request.validate({"email": "required|email", "password": "required|string"})
        if auth.attempt(request, data["email"], data["password"]) is None:
            raise ValidationError({"email": ["Those credentials don't match our records."]})
        return redirect(auth.intended(request), 303)

    def register_form(self, request):
        return render("Auth/Register", title="Create an account")

    def register(self, request):
        data = request.validate({
            "name": "required|string|max:100",
            "email": "required|email|max:255|unique:users,email",
            "password": "required|string|min:8|confirmed",
        })
        user = User.create(**data)
        auth.login(request, user)
        request.session.flash("success", "Your account has been created.")
        return redirect("/", 303)

    def logout(self, request):
        auth.logout(request)
        return redirect("/", 303)
