"""Unified ASGI application routing requests to FastAPI (Partner API)

and Django (Admin Panel).
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_application = get_asgi_application()

# Import FastAPI application
from api.main import app as fastapi_application


FASTAPI_PREFIXES = (
    "/v1",
    "/health",
    "/auth",
    "/registration",
    "/dashboard/stats",
    "/restaurant",
    "/orders",
    "/menu",
    "/offers",
    "/earnings",
    "/reviews",
    "/notifications",
    "/support",
    "/settings",
)


def _is_fastapi_path(path: str) -> bool:
    return any(path == prefix or path.startswith(f"{prefix}/") for prefix in FASTAPI_PREFIXES)


async def application(scope, receive, send):
    """Route API paths to FastAPI, all other paths to Django."""
    if scope["type"] in ("http", "websocket"):
        path = scope.get("path", "")
        if _is_fastapi_path(path):
            await fastapi_application(scope, receive, send)
            return
    await django_application(scope, receive, send)
