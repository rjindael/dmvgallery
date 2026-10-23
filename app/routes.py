"""
Define web routes for your Circus application.
"""
from app.controllers.auth import AuthController
from app.controllers.home import home
from srv.http.router import router

router.get("/", home, name="home")

with router.group(middleware=["guest"]):
    router.get("/login", (AuthController, "login_form"), name="login")
    router.post("/login", (AuthController, "login"), middleware=["throttle:10,1"])
    router.get("/register", (AuthController, "register_form"), name="register")
    router.post("/register", (AuthController, "register"), middleware=["throttle:5,1"])

router.post("/logout", (AuthController, "logout"), name="logout", middleware=["auth"])
router.get("/invite", (AuthController, "invite"), name="invite", middleware=["auth"])

with router.group(prefix="/api", without=["session", "user", "csrf"]):
    router.get("/health", lambda request: {"ok": True})
