import secrets
from datetime import datetime, timedelta, timezone

from srv.db import Model
from srv.db import connection as db


def new_code():
    # no 0/O or 1/I/l, people read these out loud
    alphabet = "23456789abcdefghjkmnpqrstuvwxyz"
    return "".join(secrets.choice(alphabet) for _ in range(10))


class Invite(Model):
    fillable = ["code", "user_id", "max_uses", "note", "expires_at"]

    @classmethod
    def make(cls, max_uses=1, note=None, days=None, user=None):
        expires = datetime.now(timezone.utc) + timedelta(days=days) if days else None
        return cls.create(code=new_code(), max_uses=max_uses, note=note, expires_at=expires, user_id=user.id if user else None)

    @classmethod
    def referral(cls, user):
        """A member's own link: no use limit, made the first time they ask for it."""
        found = cls.where("user_id", user.id).where_null("max_uses").first()
        return found or cls.make(max_uses=None, note="referral", user=user)

    @staticmethod
    def redeem(code):
        """Use up one go of a code. Returns who made it (or None for a cli code), False if it's no good.
        One UPDATE, so two people can't both squeeze through on the last use."""
        row = db.select_one(
            "UPDATE invites SET uses = uses + 1, updated_at = now() "
            "WHERE code = %s AND (max_uses IS NULL OR uses < max_uses) AND (expires_at IS NULL OR expires_at > now()) "
            "RETURNING id, user_id",
            [(code or "").strip()],
        )
        if row is None:
            return False
        return row["user_id"]
