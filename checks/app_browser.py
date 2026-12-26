import json
import os
from threading import Thread
from playwright.sync_api import sync_playwright
from nuer_app.main import server, start
def check():
    with server(start(),0) as app, sync_playwright() as pw:
        Thread(target=app.serve_forever,daemon=True).start()
        browser=pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
