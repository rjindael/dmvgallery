from srv.db import BelongsToMany, Model
from srv.security import hash_password


class User(Model):
    fillable = ["name", "email", "password"]
    hidden = ["password"]

    favorites = BelongsToMany("Plate", pivot="favorites", foreign_pivot_key="user_id", related_pivot_key="plate_id")

    def saving(self):
        # always hash what was set. something that already looks like a hash gets hashed too:
        # trusting it would let a sign up pick its own (very slow) scrypt cost
        if self.is_dirty("password") and not getattr(self, "_hashed", False):
            self.password = hash_password(self.password)
        self._hashed = False

    def set_hashed_password(self, hashed):
        """For code that already has a hash it made itself (rehash on login, imports)."""
        self.password = hashed
        self._hashed = True
