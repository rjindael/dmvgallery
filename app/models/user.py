from srv.db import Model
from srv.security import hash_password


class User(Model):
    fillable = ["name", "email", "password"]
    hidden = ["password"]

    def saving(self):
        if self.is_dirty("password") and not self.password.startswith("scrypt$"):
            self.password = hash_password(self.password)
