def up(schema):
    with schema.create("{{ table }}") as t:
        t.id()
        t.timestamps()


def down(schema):
    schema.drop("{{ table }}")
