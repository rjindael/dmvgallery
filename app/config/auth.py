from srv.config import env

model = "app.models.user.User"
login_path = "/login"
home_path = "/"

# who can make an account:
#   open    anyone (the default)
#   invite  only with an invite code (python circus.py users:invite) or a member's referral link
#   closed  nobody through the site; make accounts with python circus.py users:create
registration = env("REGISTRATION", "open")

# in invite mode, whether signed in members get their own referral link
referrals = env("REFERRALS", True)
