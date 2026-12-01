"""Shared FastAPI vs Django path routing helpers for ASGI and WSGI entrypoints."""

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


def is_fastapi_path(path: str) -> bool:
    """Return True if the request path belongs to a FastAPI endpoint."""
    return any(path == prefix or path.startswith(f"{prefix}/") for prefix in FASTAPI_PREFIXES)
