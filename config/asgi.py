"""Unified ASGI application routing requests to FastAPI (Partner API)

and Django (Admin Panel).
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_application = get_asgi_application()

# Import FastAPI application
from api.main import app as fastapi_application
from config.routing import is_fastapi_path


async def application(scope, receive, send):
    """Route API paths to FastAPI, all other paths to Django."""
    if scope["type"] in ("http", "websocket"):
        path = scope.get("path", "")
        if is_fastapi_path(path):
            await fastapi_application(scope, receive, send)
            return
    await django_application(scope, receive, send)
