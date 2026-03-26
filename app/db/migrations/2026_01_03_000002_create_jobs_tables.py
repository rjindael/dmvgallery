def up(schema):
    with schema.create("jobs") as t:
        t.id()
        t.string("queue", 64).default("default")
        t.text("task")
        t.jsonb("payload").default({})
        t.small_integer("priority").default(0)
        t.small_integer("attempts").default(0)
        t.small_integer("max_attempts").default(1)
        t.integer("timeout").default(600)
        t.text("last_error").nullable()
        t.timestamp("available_at").default_raw("now()")
        t.timestamp("reserved_at").nullable()
        t.timestamp("created_at").default_raw("now()")
        t.index(["queue", "priority", "id"], where='"reserved_at" IS NULL', name="jobs_pending_index")

    with schema.create("failed_jobs") as t:
        t.id()
        t.string("queue", 64)
        t.text("task")
        t.jsonb("payload")
        t.text("error")
        t.timestamp("failed_at").default_raw("now()")

    with schema.create("schedule_runs") as t:
        t.text("name").primary()
        t.timestamp("last_run")


def down(schema):
    schema.drop("schedule_runs")
    schema.drop("failed_jobs")
    schema.drop("jobs")
