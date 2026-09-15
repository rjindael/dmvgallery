from app import stats
from app.controllers.shared import cards, random_plates
from app.models.source import Source
from srv.view import lazy, render


class HomeController:
    def index(self, request):
        featured = random_plates(1, stories=True, statuses=["denied"])
        return render("Home", {
            "overview": stats.overview(),
            "states": stats.by_state(),
            "featured": cards(featured)[0] if featured else None,
            "fresh": lambda: cards(random_plates(18)),
            "stories": lambda: cards(random_plates(6, stories=True)),
            "patterns": lambda: stats.patterns()[:12],
        }, head={
            "description": "A searchable archive of personalized license plate applications and restricted configurations released by state motor vehicle agencies.",
        })

    def stats(self, request):
        choices = stats.approval_states()
        pick = request.input("approval", "CA")
        pick = pick if pick in choices else (choices[0] if choices else "CA")
        return render("Stats", {
            "overview": stats.overview(),
            "states": stats.by_state(),
            "years": stats.by_year(),
            "reasons": stats.reasons(),
            "patterns": stats.patterns(),
            "everywhere": stats.everywhere(),
            "approval_states": stats.approval_states(),
            "approval": lambda: {"state": pick, "rows": stats.approval_rate(pick)},
            "players": stats.players(),
        }, title="Statistics")

    def sources(self, request):
        rows = Source.query().with_("state").order_by("state_code").order_by("year_from").get()
        return render("Sources", {
            "sources": [
                {**s.to_dict(), "years": s.years, "state": {"name": s.state.name, "slug": s.state.slug} if s.state else None}
                for s in rows
            ],
        }, title="Sources", head={"description": "Public records releases used by DMV Gallery, with links to the original files."})

    def wall(self, request):
        return render("Wall", {"plates": cards(random_plates(64)), "more": lazy(lambda: cards(random_plates(64)))},
                      title="Gallery")

    def about(self, request):
        return render("About", {"overview": stats.overview()}, title="About")
