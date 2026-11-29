from app import stats
from app.controllers.shared import card_page, cards, random_plates, year_records
from app.models.plate import Plate
from app.models.source import Source
from srv.view import render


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
            # what discord, slack etc. show for a link to the site
            "title": "DMV Gallery",
            "description": "American personalized license plate application viewer",
            "url": request.full_url,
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
            "year_records": lambda: year_records(request),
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
        }, title="Data", head={"description": "Public records releases used by DMV Gallery, with links to the original files."})

    def wall(self, request):
        view = "3d" if request.input("view") == "3d" else "grid"
        if view == "3d":
            return render("Wall", {"view": view, "plates": cards(random_plates(64))}, title="Gallery")
        # a fixed shuffle: states come mixed together, and page 2 is always the same page 2
        shuffled = Plate.query().order_by_raw("mod(id * 2654435761, 4294967296)")
        return render("Wall", {"view": view, "grid": card_page(request.paginate(shuffled, per_page=40, max_per_page=80))},
                      title="Gallery")

    def about(self, request):
        return render("About", {"overview": stats.overview()}, title="About")
