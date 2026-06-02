from srv.db import BelongsToMany, Model
from srv.security import hash_password


class User(Model):
    fillable = ["name", "email", "password"]
    hidden = ["password"]

    favorites = BelongsToMany("Plate", pivot="favorites", foreign_pivot_key="user_id", related_pivot_key="plate_id")

    def saving(self):
        if self.is_dirty("password") and not self.password.startswith("scrypt$"):
            self.password = hash_password(self.password)
