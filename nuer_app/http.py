import json
from http.server import BaseHTTPRequestHandler
from . import routes
from .config import MAX_BYTES
HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
           "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}
