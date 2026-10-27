def up(schema):
    with schema.create("invites") as t:
        t.id()
        t.citext("code").unique()
        t.foreign_id("user_id").nullable().null_on_delete()
        t.integer("max_uses").nullable()
        t.integer("uses").default(0)
        t.text("note").nullable()
        t.timestamp("expires_at").nullable()
        t.timestamps()
    with schema.table("users") as t:
        t.foreign_id("invited_by", "users").nullable().null_on_delete()


def down(schema):
    with schema.table("users") as t:
        t.drop_column("invited_by")
    schema.drop("invites")
