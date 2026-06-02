def up(schema):
    with schema.create("states") as t:
        t.char("code", 2).primary()
        t.text("name")
        t.text("slug").unique()
        t.text("caption").default("")
        t.jsonb("style").default({})
        t.small_integer("tile_x")
        t.small_integer("tile_y")
        t.integer("plates_count").default(0)
        t.timestamps()


def down(schema):
    schema.drop("states")
