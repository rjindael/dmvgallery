from app.controllers.shared import card_page, cards, random_plates
from app.models.plate import STATUSES, Plate, normalize
from srv.db import Query, execute, raw, transaction
from srv.http.response import back, redirect
from srv.view import render

SHUFFLE = raw("mod(id * 2654435761, 4294967296)")  # a fixed shuffle: every state mixed in, page 2 is always page 2

SORTS = {
    "mixed": [SHUFFLE],
    "featured": [raw("has_story DESC"), SHUFFLE],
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
        "sort": request.input("sort") if request.input("sort") in SORTS else "mixed",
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
        page = request.paginate(q, per_page=48, max_per_page=96)
        years = Query("plates").select("year").distinct().where_not_null("year").order_by("-year").pluck("year")
        return render("Plates/Index", {
            "plates": card_page(page),
            "filters": f,
            "statuses": STATUSES,
            "years": years,
        }, title="Browse")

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
            f"Personalized plate record {plate.text}, {plate.state.name}. Status: {plate.status}."
        )
        return render("Plates/Show", {
            "plate": detail,
            "crowd": crowd,
            "favorite": favorite,
            "similar": lambda: cards(plate.similar(12)),
            "elsewhere": lambda: card_page(request.paginate(plate.elsewhere(), per_page=12, name="others")),
        }, title=title, head={"description": description[:200], "url": request.full_url})

    def favorite(self, request, plate: Plate):
        # count off the rows actually inserted/deleted so double clicks can't skew it
        key = [request.user.id, plate.id]
        with transaction():
            removed = execute("DELETE FROM favorites WHERE user_id = %s AND plate_id = %s", key)
            if removed:
                execute("UPDATE plates SET favorites_count = greatest(favorites_count - 1, 0) WHERE id = %s", [plate.id])
            else:
                added = execute(
                    "INSERT INTO favorites (user_id, plate_id) VALUES (%s, %s) ON CONFLICT DO NOTHING", key
                )
                if added:
                    execute("UPDATE plates SET favorites_count = favorites_count + 1 WHERE id = %s", [plate.id])
        return back(request, f"/plates/{plate.id}")

    def favorites(self, request):
        saved = request.user.related("favorites").order_by_raw('"favorites"."created_at" DESC')
        return render("Favorites", {"plates": card_page(request.paginate(saved, per_page=24))}, title="Saved Plates")

