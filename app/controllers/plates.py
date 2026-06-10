from app.controllers.shared import cards, random_plates
from app.models.plate import STATUSES, Plate, normalize
from srv.db import Query, raw
from srv.http.response import back, redirect
from srv.view import render

SORTS = {
    "featured": [raw("has_story DESC"), "-id"],
    "newest": [raw("year DESC NULLS LAST"), "-id"],
    "oldest": [raw("year ASC NULLS LAST"), "id"],
    "az": ["normalized", "id"],
}


def filtered(request):
    q = Plate.query()
    f = {
        "q": (request.input("q") or "").strip()[:80],
        "state": (request.input("state") or "").upper()[:2],
        "status": request.input("status") or "",
        "year": request.int("year", 0),
        "story": request.input("story") in ("1", "true", "on"),
        "sort": request.input("sort") if request.input("sort") in SORTS else "featured",
    }
    q.search(f["q"]).in_state(f["state"]).status(f["status"])
    if f["year"]:
        q.where("year", f["year"])
    if f["story"]:
        q.with_story()
    if f["q"]:
        # with a search term, closest plate text first
        q.order_by_raw("(normalized = %s) DESC", normalize(f["q"]))
    for o in SORTS[f["sort"]]:
        q.order_by(o)
    return q, f


class PlateController:
    def index(self, request):
        q, f = filtered(request)
        page = q.paginate(request.int("page", 1, min=1), 48)
        years = Query("plates").select("year").distinct().where_not_null("year").order_by("-year").pluck("year")
        return render("Plates/Index", {
            "plates": {**page.to_dict(), "data": cards(page.items)},
            "filters": f,
            "statuses": STATUSES,
            "years": years,
        }, title="Browse plates")

    def random(self, request):
        story = request.input("story") in ("1", "true")
        found = random_plates(1, stories=story)
        if not found:
            return redirect("/plates")
        return redirect(f"/plates/{found[0].id}")

    def show(self, request, plate: Plate):
        plate.load("state", "source")
        crowd = None
        if plate.guesses_count:
            crowd = {"guesses": plate.guesses_count, "denied": plate.guesses_denied}
        favorite = False
        if request.user:
            favorite = Query("favorites").where({"user_id": request.user.id, "plate_id": plate.id}).exists()
        detail = plate.to_dict()
        detail["source"] = {**plate.source.to_dict(), "years": plate.source.years} if plate.source else None
        title = f"{plate.text} ({plate.state.name})"
        description = plate.customer_meaning or plate.reviewer_comments or (
            f"A {plate.status} personalized plate from {plate.state.name}."
        )
        return render("Plates/Show", {
            "plate": detail,
            "crowd": crowd,
            "favorite": favorite,
            "similar": lambda: cards(plate.similar(12)),
            "elsewhere": lambda: cards(plate.elsewhere()),
        }, title=title, head={"description": description[:200], "url": request.full_url})

    def favorite(self, request, plate: Plate):
        user = request.user
        exists = Query("favorites").where({"user_id": user.id, "plate_id": plate.id}).exists()
        if exists:
            type(user).favorites.detach(user, plate.id)
            Plate.query().where("id", plate.id).decrement("favorites_count")
        else:
            type(user).favorites.attach(user, plate.id)
            Plate.query().where("id", plate.id).increment("favorites_count")
        return back(request, f"/plates/{plate.id}")

    def favorites(self, request):
        plates = request.user.related("favorites").order_by_raw('"favorites"."created_at" DESC').limit(500).get()
        return render("Favorites", {"plates": cards(plates)}, title="Your favorites")

