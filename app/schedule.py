from app.jobs.scrape import scrape_all
from srv import cache
from srv.http.session import store
from srv.schedule import scheduler

scheduler.every(hours=1).run(lambda: store().gc(), name="session gc")
scheduler.every(hours=1).run(cache.gc, name="cache gc")

# sources rarely change, but check for new releases weekly
scheduler.cron("30 4 * * 1").dispatch(scrape_all)
