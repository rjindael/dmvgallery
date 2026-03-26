def up(schema):
    with schema.create("sessions") as t:
        t.text("id").primary()
        t.foreign_id("user_id").nullable().cascade().index()
        t.jsonb("payload").default({})
        t.inet("ip_address").nullable()
        t.text("user_agent").nullable()
        t.timestamp("last_activity").default_raw("now()").index()


def down(schema):
    schema.drop("sessions")
