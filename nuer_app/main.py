from http.server import ThreadingHTTPServer
import argparse
import torch
from . import config
from .http import Handler
from .service import Service
from .weights import load_all

SCRIPTS = ("composer", "state", "api", "render", "preferences", "export", "app")
FILES = {
    "index.html": "text/html",
    "style.css": "text/css",
    **{name + ".js": "text/javascript" for name in SCRIPTS},
}


def assets(root=config.WEB):
    return {
        "/" if f == "index.html" else "/" + f: ((root / f).read_bytes(), mime)
        for f, mime in FILES.items()
    }


def server(service, port=config.PORT, static=None):
    data = assets() if static is None else static
    app = ThreadingHTTPServer((config.HOST, config.port(port)), Handler)
    app.service, app.assets = service, data
    app.host = f"{config.HOST}:{app.server_port}"
    return app


def arguments(args=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=config.PORT)
    return parser.parse_args(args)


def start():
    torch.set_num_threads(2)
    return Service(load_all())


def main():
    args = arguments()
    with server(start(), args.port) as app:
        print("Open http://" + app.host, flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
