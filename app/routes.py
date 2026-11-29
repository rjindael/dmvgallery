"""
Define web routes for your Circus application.
"""
import app.providers  # noqa: F401
from app.controllers import api
from app.controllers.auth import AuthController
from app.controllers.check import CheckController
from app.controllers.game import GameController
from app.controllers.home import HomeController
from app.controllers.plates import PlateController
from app.controllers.seo import robots, sitemap
from app.controllers.states import StateController
from srv.http.router import router

router.get("/", (HomeController, "index"), name="home")
router.get("/about", (HomeController, "about"), name="about")
router.get("/sources", (HomeController, "sources"), name="sources")
router.get("/stats", (HomeController, "stats"), name="stats")
router.get("/wall", (HomeController, "wall"), name="wall")

router.get("/plates", (PlateController, "index"), name="plates.index")
router.get("/plates/random", (PlateController, "random"), name="plates.random")
router.get("/plates/{plate:int}", (PlateController, "show"), name="plates.show")
router.post("/plates/{plate:int}/favorite", (PlateController, "favorite"), name="plates.favorite", middleware=["auth"])
router.get("/favorites", (PlateController, "favorites"), name="favorites", middleware=["auth"])

router.get("/states", (StateController, "index"), name="states.index")
router.get("/states/{slug:slug}", (StateController, "show"), name="states.show")

router.get("/play", (GameController, "show"), name="play", middleware=["throttle:120,1"])
router.post("/play/{plate:int}", (GameController, "guess"), name="play.guess", middleware=["throttle:40,1"])

router.get("/check", (CheckController, "index"), name="check", middleware=["throttle:60,1"])

with router.group(without=["session", "user", "csrf"]):
    router.get("/robots.txt", robots)
    router.get("/sitemap.xml", sitemap)

with router.group(middleware=["guest"]):
    router.get("/login", (AuthController, "login_form"), name="login")
    router.post("/login", (AuthController, "login"), middleware=["throttle:10,1"])
    router.get("/register", (AuthController, "register_form"), name="register")
    router.post("/register", (AuthController, "register"), middleware=["throttle:5,1"])

router.post("/logout", (AuthController, "logout"), name="logout", middleware=["auth"])
router.get("/invite", (AuthController, "invite"), name="invite", middleware=["auth"])

api_group = {
    "prefix": "/api",
    "name": "api.",
    "middleware": ["cors", "throttle:300,1"],
    "without": ["session", "user", "csrf"],
}

with router.group(**api_group):
    router.get("/health", api.health, name="health")
    router.get("/plates", api.plates, name="plates")
    router.get("/plates/random", api.random, name="random")
    router.get("/plates/{plate:int}", api.plate, name="plate")
    router.get("/states", api.states, name="states")
    router.get("/stats", api.summary, name="stats")
    router.get("/check", api.check, name="check")
