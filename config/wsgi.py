"""Unified WSGI application routing API paths to FastAPI and other paths to Django."""

from http import HTTPStatus
import os

from asgiref.sync import async_to_sync
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django_application = get_wsgi_application()

from api.main import app as fastapi_application
from config.routing import is_fastapi_path


def _build_asgi_scope(environ):
    """Build an ASGI HTTP scope dictionary from a WSGI environ mapping."""
    path = environ.get("PATH_INFO", "")
    headers = []
    if environ.get("CONTENT_TYPE"):
        headers.append((b"content-type", environ["CONTENT_TYPE"].encode("latin-1")))
    if environ.get("CONTENT_LENGTH"):
        headers.append((b"content-length", environ["CONTENT_LENGTH"].encode("latin-1")))
    for key, value in environ.items():
        if key.startswith("HTTP_"):
            header_name = key[5:].replace("_", "-").lower().encode("latin-1")
            headers.append((header_name, str(value).encode("latin-1")))

    server_port = environ.get("SERVER_PORT") or "80"
    remote_port = environ.get("REMOTE_PORT") or "0"
    return {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": environ.get("SERVER_PROTOCOL", "HTTP/1.1").replace("HTTP/", ""),
        "method": environ.get("REQUEST_METHOD", "GET"),
        "scheme": environ.get("wsgi.url_scheme", "http"),
        "path": path,
        "raw_path": path.encode("latin-1"),
        "query_string": environ.get("QUERY_STRING", "").encode("latin-1"),
        "root_path": environ.get("SCRIPT_NAME", ""),
        "headers": headers,
        "client": (environ.get("REMOTE_ADDR", "127.0.0.1"), int(remote_port)),
        "server": (environ.get("SERVER_NAME", "localhost"), int(server_port)),
    }


def _read_wsgi_body(environ) -> bytes:
    """Read the incoming HTTP body from a WSGI environ stream."""
    wsgi_input = environ.get("wsgi.input")
    if wsgi_input is None:
        return b""
    content_length = environ.get("CONTENT_LENGTH")
    if content_length:
        length = int(content_length)
        return wsgi_input.read(length) if length > 0 else b""
    if "chunked" in environ.get("HTTP_TRANSFER_ENCODING", "").lower():
        return wsgi_input.read()
    return b""


def _run_fastapi_wsgi(environ, start_response):
    """Execute the FastAPI ASGI application for a single WSGI request."""
    scope = _build_asgi_scope(environ)
    body = _read_wsgi_body(environ)
    request_sent = False
    status_code = 500
    response_headers = []
    body_chunks = []

    async def receive():
        nonlocal request_sent
        if not request_sent:
            request_sent = True
            return {"type": "http.request", "body": body, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        nonlocal status_code, response_headers
        if message["type"] == "http.response.start":
            status_code = message["status"]
            response_headers = [
                (k.decode("latin-1"), v.decode("latin-1"))
                for k, v in message.get("headers", [])
            ]
        elif message["type"] == "http.response.body":
            chunk = message.get("body", b"")
            if chunk:
                body_chunks.append(chunk)

    async_to_sync(fastapi_application)(scope, receive, send)

    try:
        phrase = HTTPStatus(status_code).phrase
        status_line = f"{status_code} {phrase}"
    except ValueError:
        status_line = str(status_code)

    start_response(status_line, response_headers)
    return body_chunks


def application(environ, start_response):
    """Route FastAPI paths to FastAPI and all other paths to Django."""
    if is_fastapi_path(environ.get("PATH_INFO", "")):
        return _run_fastapi_wsgi(environ, start_response)
    return django_application(environ, start_response)
