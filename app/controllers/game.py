from app import stats
from app.models.guess import Guess
from app.models.plate import Plate
from srv.config import config
from srv.db import execute, select_one, transaction
from srv.http.errors import abort
from srv.http.response import redirect
from srv.view import render

# anything that hints at the answer stays out of the guessing screen
HIDDEN_UNTIL_GUESSED = (
    "status", "reviewer_comments", "reason", "reason_code", "guesses_count", "guesses_denied", "extra",
)


def score(session):
    return session.get("game") or {"played": 0, "correct": 0, "streak": 0, "best": 0}


def playable():
    return (
        Plate.query()
        .with_story()
        .where_in("status", ["approved", "denied"])
        .where_not_null("customer_meaning")
    )


class GameController:
    def show(self, request):
        # start the player's session here, so their votes count from the first one
        if "game" not in request.session.data:
            request.session["game"] = score(request.session)
        sid = request.session.id
        reveal = request.int("reveal", 0)
        if reveal:
            guess = Guess.where({"plate_id": reveal, "session_id": sid}).first()
            plate = Plate.find(reveal) if guess else None
            if plate:
                return render("Play", {
                    "mode": "reveal",
                    "plate": plate.to_dict(),
                    "guess": {"denied": guess.denied, "correct": guess.correct},
                    "crowd": {"guesses": plate.guesses_count, "denied": plate.guesses_denied},
                    "score": score(request.session),
                    "leaders": lambda: stats.leaderboard(),
                }, title="Review Game")

        q = playable().where_raw(
            "NOT EXISTS (SELECT 1 FROM guesses g WHERE g.plate_id = plates.id AND g.session_id = %s)", sid
        )
        if request.user:
            q.where_raw(
                "NOT EXISTS (SELECT 1 FROM guesses g WHERE g.plate_id = plates.id AND g.user_id = %s)", request.user.id
            )
        plate = q.in_random_order().first()
        if plate is None:
            return render("Play", {"mode": "done", "score": score(request.session), "leaders": lambda: stats.leaderboard()}, title="Review Game")
        shown = {k: v for k, v in plate.to_dict().items() if k not in HIDDEN_UNTIL_GUESSED}
        return render("Play", {
            "mode": "guess",
            "plate": shown,
            "score": score(request.session),
            "players": lambda: stats.players(),
            "leaders": lambda: stats.leaderboard(),
        }, title="Review Game")

    def guess(self, request, plate: Plate):
        if plate.status not in ("approved", "denied") or not plate.customer_meaning:
            abort(422, "That plate isn't part of the game")
        data = request.validate({"denied": "required|bool"})
        correct = data["denied"] == (plate.status == "denied")
        with transaction():
            if request.user and select_one(
                "SELECT 1 AS x FROM guesses WHERE plate_id = %s AND user_id = %s", [plate.id, request.user.id]
            ):
                # already voted on this one from another session
                return redirect(f"/play?reveal={plate.id}", 303)
            row = select_one(
                "INSERT INTO guesses (plate_id, user_id, session_id, denied, correct) VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (plate_id, session_id) DO NOTHING RETURNING id",
                [plate.id, request.user.id if request.user else None, request.session.id, data["denied"], correct],
            )
            # crowd numbers only count sessions that already existed: dropping the cookie and voting again
            # would otherwise make a brand new "player" every time
            returning = request.cookies.get(config("session.cookie", "circus_session")) == request.session.id
            if row and (returning or request.user):
                execute(
                    "UPDATE plates SET guesses_count = guesses_count + 1, guesses_denied = guesses_denied + %s "
                    "WHERE id = %s",
                    [int(data["denied"]), plate.id],
                )
        if row:
            s = score(request.session)
            s["played"] += 1
            s["correct"] += int(correct)
            s["streak"] = s["streak"] + 1 if correct else 0
            s["best"] = max(s["best"], s["streak"])
            request.session["game"] = s
        return redirect(f"/play?reveal={plate.id}", 303)
