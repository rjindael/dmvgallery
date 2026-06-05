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
            "description": "Every rejected vanity plate in America we could get our hands on, straight from DMV public records.",
        })

    def stats(self, request):
        return render("Stats", {
            "overview": stats.overview(),
            "states": stats.by_state(),
            "years": stats.by_year(),
            "reasons": stats.reasons(),
            "patterns": stats.patterns(),
            "everywhere": stats.everywhere(),
            "approval": stats.approval_rate(),
            "players": stats.players(),
        }, title="Stats")

    def sources(self, request):
        rows = Source.query().with_("state").order_by("state_code").order_by("year_from").get()
        return render("Sources", {
            "sources": [
                {**s.to_dict(), "years": s.years, "state": {"name": s.state.name, "slug": s.state.slug} if s.state else None}
                for s in rows
            ],
        }, title="Sources", head={"description": "Where every plate on DMV Gallery comes from."})

    def wall(self, request):
        return render("Wall", {"plates": cards(random_plates(64)), "more": lazy(lambda: cards(random_plates(64)))},
                      title="The Wall")

    def about(self, request):
        return render("About", {"overview": stats.overview()}, title="About")
