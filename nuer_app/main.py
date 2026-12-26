from http.server import ThreadingHTTPServer
import argparse
import torch
from . import config
from .http import Handler
from .service import Service
from .weights import load_all
SCRIPTS = ("composer", "state", "api", "render", "preferences", "export", "app")
FILES = {"index.html": "text/html", "style.css": "text/css",
         **{name+".js": "text/javascript" for name in SCRIPTS}}
def assets(root=config.WEB):
    return {"/" if f=="index.html" else "/"+f: ((root/f).read_bytes(), mime)
            for f, mime in FILES.items()}
