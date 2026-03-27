"""WSGI entrypoint: gunicorn server:app"""
from srv.app import create_app

app = create_app()
