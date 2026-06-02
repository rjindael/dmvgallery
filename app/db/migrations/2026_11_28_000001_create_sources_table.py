def up(schema):
    with schema.create("sources") as t:
        t.id()
        t.text("slug").unique()
        t.char("state_code", 2).references("states", "code").cascade().index()
        t.text("title")
        t.text("description").default("")
        t.text("url")
        t.text("page_url").nullable()
        t.text("provenance").default("")
        t.text("format")
        t.small_integer("year_from").nullable()
        t.small_integer("year_to").nullable()
        t.text("checksum").nullable()
        t.integer("rows_count").default(0)
        t.timestamp("fetched_at").nullable()
        t.text("last_error").nullable()
        t.timestamps()


def down(schema):
    schema.drop("sources")
