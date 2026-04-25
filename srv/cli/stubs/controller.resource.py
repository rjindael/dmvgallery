from srv.http.response import redirect
from srv.view import render


class {{ name }}:
    def index(self, request):
        return render("{{ page }}/Index")

    def create(self, request):
        return render("{{ page }}/Create")

    def store(self, request):
        data = request.validate({})
        return redirect("/")

    def show(self, request, **params):
        return render("{{ page }}/Show")

    def edit(self, request, **params):
        return render("{{ page }}/Edit")

    def update(self, request, **params):
        data = request.validate({})
        return redirect("/")

    def destroy(self, request, **params):
        return redirect("/")
