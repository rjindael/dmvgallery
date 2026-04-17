from srv import cache
from srv.http.session import store
from srv.schedule import scheduler

scheduler.every(hours=1).run(lambda: store().gc(), name="session gc")
scheduler.every(hours=1).run(cache.gc, name="cache gc")
