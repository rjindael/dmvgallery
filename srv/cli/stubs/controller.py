from srv.view import render


class {{ name }}:
    def index(self, request):
        return render("{{ page }}/Index")
