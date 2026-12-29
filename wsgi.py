"""Production WSGI application entrypoint for ReleaseGuard."""

from app import create_app

application = create_app()
