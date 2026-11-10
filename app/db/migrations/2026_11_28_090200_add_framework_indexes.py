def up(schema):
    # the claim query: ready jobs by queue, highest priority then oldest
    schema.statement("CREATE INDEX IF NOT EXISTS jobs_claim_index ON jobs (queue, priority DESC, id)")
    # unique dispatches look for the same task still waiting
    schema.statement("CREATE INDEX IF NOT EXISTS jobs_waiting_task_index ON jobs (task) WHERE reserved_at IS NULL")
    schema.statement("CREATE INDEX IF NOT EXISTS invites_user_id_index ON invites (user_id)")
    schema.statement("CREATE INDEX IF NOT EXISTS users_invited_by_index ON users (invited_by)")
    schema.statement("CREATE INDEX IF NOT EXISTS rate_limits_window_start_index ON rate_limits (window_start)")


def down(schema):
    for name in ("jobs_claim_index", "jobs_waiting_task_index", "invites_user_id_index",
                 "users_invited_by_index", "rate_limits_window_start_index"):
        schema.statement(f"DROP INDEX IF EXISTS {name}")
