from app.jobs.scrape import scrape_all
from srv import cache
from srv.http.session import store
from srv.schedule import scheduler

scheduler.every(hours=1).run(lambda: store().gc(), name="session gc")
scheduler.every(hours=1).run(cache.gc, name="cache gc")

# sources rarely change, but check for new releases weekly. being an interval
# (not a cron) means a fresh deploy kicks off the first scrape right away
scheduler.every(days=7).dispatch(scrape_all)
