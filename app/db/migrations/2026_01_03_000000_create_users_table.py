def up(schema):
    with schema.create("users") as t:
        t.id()
        t.string("name")
        t.citext("email").unique()
        t.text("password")
        t.timestamp("email_verified_at").nullable()
        t.timestamps()


def down(schema):
    schema.drop("users")
