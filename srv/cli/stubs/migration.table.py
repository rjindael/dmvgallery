def up(schema):
    with schema.table("{{ table }}") as t:
        pass


def down(schema):
    with schema.table("{{ table }}") as t:
        pass
