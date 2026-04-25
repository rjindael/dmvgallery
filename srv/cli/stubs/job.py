from srv.queue import job


@job(queue="default", retries=3)
def {{ name }}():
    pass
