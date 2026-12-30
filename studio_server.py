"""Run with python studio_server.py from the extracted project."""

from http.server import BaseHTTPRequestHandler
import json
from threading import Lock
from http.server import ThreadingHTTPServer

from studio_chat import ROOT, Chats, models
from studio_feedback import submit
from pilot_session import Pilot

ASSETS = {
    "/": ("index.html", "text/html"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "text/javascript"),
    "/review.js": ("review.js", "text/javascript"),
}


ASSETS.update(
    {
        "/pilot": ("pilot.html", "text/html"),
        "/pilot.js": ("pilot.js", "text/javascript"),
        "/pilot.css": ("pilot.css", "text/css"),
    }
)


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def invalid_number(_):
    raise ValueError("Invalid JSON number")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, code, payload, mime="application/json"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != self.server.host or self.path not in ASSETS:
            return self.respond(404, {})
        name, mime = ASSETS[self.path]
        self.respond(200, (ROOT / "studio" / name).read_bytes(), mime)

    def do_POST(self):
        if (
            self.headers.get("Host") != self.server.host
            or self.headers.get("Origin") != "http://" + self.server.host
            or len(self.headers.get_all("Content-Type", [])) != 1
            or self.headers.get_content_type() != "application/json"
            or self.headers.get_content_charset("utf-8") != "utf-8"
        ):
            return self.respond(403, {})
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()
                    or "Transfer-Encoding" in self.headers):
                return self.respond(400, {"error": "Expected one decimal body length."})
            size = int(lengths[0])
            if not 0 < size <= 32000:
                return self.respond(413, {})
            body = self.rfile.read(size)
            if len(body) != size:
                raise ValueError("Incomplete body")
            data = json.loads(body.decode("utf-8"), object_pairs_hook=unique_object,
                              parse_constant=invalid_number)
            if not isinstance(data, dict):
                raise ValueError("Expected object")
            json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        except (ValueError, RecursionError):
            return self.respond(400, {"error": "Expected a valid UTF-8 JSON object."})
        try:
            with self.server.lock:
                chats = self.server.chats
                if self.path == "/pilot-api":
                    result = self.server.pilot.handle(data)
                elif self.path == "/chat":
                    result = chats.send(
                        data.get("mode"), data.get("text"), data.get("parent")
                    )
                elif self.path == "/review":
                    result = submit(chats, data)
                elif self.path == "/clear":
                    chats.items.clear()
                    result = {}
                else:
                    return self.respond(404, {})
            self.respond(200, result)
        except (ValueError, RecursionError) as exc:
            self.respond(400, {"error": str(exc)})
        except Exception:
            self.respond(
                500, {"error": "Local operation failed. Check storage and model files."}
            )


def server(respond, port=8765, container=False):
    httpd = ThreadingHTTPServer(
        ("0.0.0.0" if container else "127.0.0.1", port), Handler
    )
    httpd.host = "127.0.0.1:" + str(httpd.server_port)
    httpd.chats, httpd.lock = Chats(respond), Lock()
    httpd.pilot = Pilot(respond)
    return httpd


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--container",
        action="store_true",
        help="Only with a loopback Docker port mapping",
    )
    with server(models(), container=cli.parse_args().container) as app:
        print("Open http://" + app.host, flush=True)
        app.serve_forever()
