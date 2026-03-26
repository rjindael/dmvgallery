from srv.view import render


def home(request):
    return render("Welcome", {"version": "1.0.0"})
