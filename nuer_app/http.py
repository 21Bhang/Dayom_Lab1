import json
from http.server import BaseHTTPRequestHandler
from . import routes
from .config import MAX_BYTES

HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
}


def size(headers):
    lengths = (headers.get_all("Content-Length", []) if hasattr(headers, "get_all")
               else [headers.get("Content-Length", "")])
    if len(lengths) != 1 or "Transfer-Encoding" in headers:
        raise ValueError("Invalid request size")
    value = lengths[0].strip(" \t")
    digits = value.lstrip("0")
    if not digits.isascii() or not digits.isdecimal() or len(digits) > len(str(MAX_BYTES)):
        raise ValueError("Invalid request size")
    length = int(digits)
    if length > MAX_BYTES:
        raise ValueError("Invalid request size")
    return length


def allowed(host, headers):
    return (
        headers.get("Host") == host
        and headers.get("Origin", "http://" + host) == "http://" + host
    )


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Invalid JSON text")
    return result


def reject_constant(_):
    raise ValueError("Invalid JSON text")


class Handler(BaseHTTPRequestHandler):
    timeout = 30

    def log_message(self, *args):
        pass

    def send(self, code, body, mime):
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for key, value in HEADERS.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def respond(self, code, data):
        self.send(
            code, json.dumps(data, ensure_ascii=False).encode(), "application/json"
        )

    def do_GET(self):
        if not allowed(self.server.host, self.headers):
            return self.respond(403, routes.error("Local access only"))
        asset = self.server.assets.get(self.path)
        if asset:
            return self.send(200, *asset)
        self.respond(*routes.get(self.server.service, self.path))

    def do_POST(self):
        if not allowed(self.server.host, self.headers):
            return self.respond(403, routes.error("Local access only"))
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, routes.error("Use JSON"))
        self.complete()

    def complete(self):
        try:
            length = size(self.headers)
            try:
                body = self.rfile.read(length)
            except TimeoutError:
                self.close_connection = True
                result = 408, routes.error("Request body timed out")
            except ConnectionResetError:
                self.close_connection = True
                return
            else:
                if len(body) != length:
                    self.close_connection = True
                    raise ValueError("Incomplete request body")
                data = json.loads(
                    body.decode(),
                    object_pairs_hook=unique_object,
                    parse_constant=reject_constant,
                )
                result = routes.post(self.server.service, self.path, data)
        except (UnicodeError, json.JSONDecodeError, RecursionError):
            result = 400, routes.error("Invalid JSON text")
        except ValueError as exc:
            result = 400, routes.error(str(exc))
        except Exception:
            result = 500, routes.error("Generation failed")
        try:
            self.respond(*result)
        except (BrokenPipeError, ConnectionResetError):
            # Stop can disconnect the browser before local generation returns.
            self.close_connection = True
