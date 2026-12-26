from http.server import ThreadingHTTPServer
import argparse
import torch
from . import config
from .http import Handler
from .service import Service
from .weights import load_all
SCRIPTS = ("composer", "state", "api", "render", "preferences", "export", "app")
