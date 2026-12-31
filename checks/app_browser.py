import json
import os
from threading import Thread
from playwright.sync_api import sync_playwright
from nuer_app.main import server, start


def check():
    with server(start(), 0) as app, sync_playwright() as pw:
        Thread(target=app.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        page = browser.new_page(viewport={"width": 1180, "height": 820})
        page.set_default_timeout(12000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://" + app.host)
        page.get_by_text("● Local", exact=True).wait_for()
        if os.getenv("PREVIEW"):
            page.screenshot(path=os.environ["PREVIEW"])
        page.fill("#text", "Ji̱n puɔl?")
        page.select_option("#model", "v5")
        page.get_by_role("button", name="Draft · Ji̱n puɔl?").click()
        assert page.input_value("#model") == "v4"
        assert page.input_value("#text") == "Ji̱n puɔl?"
        page.once("dialog", lambda d: d.dismiss())
        page.click(".cards button")
        assert page.input_value("#text") == "Ji̱n puɔl?"
        page.once("dialog", lambda d: d.accept())
        page.click(".cards button")
        assert page.input_value("#text") == "Malɛ! Ji̱n puɔl?"
        # Hold the request so even a fast local model cannot race cancellation.
        held = []
        page.route("**/api/v1/chat", lambda route: held.append(route))
        for key in ("Escape", "Enter"):
            with page.expect_request("**/api/v1/chat"):
                page.click("#send")
            page.wait_for_selector("#stop:focus")
            assert page.get_attribute("#messages", "aria-busy") == "true"
            page.keyboard.press(key)
            page.wait_for_selector("#text:focus")
            assert page.get_attribute("#messages", "aria-busy") == "false"
            assert page.input_value("#text") == "Malɛ! Ji̱n puɔl?"
            assert page.locator("article").count() == 0
            assert "preserved" in page.inner_text("#status")
            held.pop().abort()
        page.unroute("**/api/v1/chat")
        page.click("#send")
        page.wait_for_selector("article:not(.user)")
        assert page.inner_text("article b") == "Nuer GPT v4"
        page.fill("#text", "Kä guur?")
        page.press("#text", "Enter")
        page.locator("article").nth(3).wait_for()
        page.click("#settings")
        page.select_option("#format", "json")
        with page.expect_download() as download:
            page.click("#download")
        assert len(json.loads(download.value.path().read_bytes())["messages"]) == 4
        page.get_by_text("Done", exact=True).click()
        page.select_option("#model", "v5")
        page.click("#keys button")
        assert page.input_value("#text") == "ɛ"
        page.fill("#text", "Malɛ!")
        page.click("#send")
        page.wait_for_selector("article:not(.user)")
        assert page.inner_text("article b") == "Nuer GPT v5"
        page.set_viewport_size({"width": 375, "height": 740})
        page.click("#menu")
        assert page.get_attribute("#menu", "aria-expanded") == "true"
        assert page.evaluate("document.activeElement.id") == "close"
        page.keyboard.press("Escape")
        assert page.is_hidden("#side")
        assert page.evaluate("document.activeElement.id") == "menu"
        assert page.get_attribute("#menu", "aria-expanded") == "false"
        page.click("#menu")
        page.locator("#recent button").last.click()
        assert page.locator("article").count() == 4
        assert page.evaluate("document.body.scrollWidth<=innerWidth")
        page.fill("#text", "Ɣän i̱")
        page.once("dialog", lambda d: d.dismiss())
        page.get_by_text("Edit last prompt").click()
        assert page.input_value("#text") == "Ɣän i̱"
        assert page.locator("article").count() == 4
        page.once("dialog", lambda d: d.accept())
        page.get_by_text("Edit last prompt").click()
        assert page.input_value("#text") == "Kä guur?"
        assert page.locator("article").count() == 2
        assert page.evaluate("document.activeElement.id") == "text"
        page.on("dialog", lambda d: d.accept())
        page.click("#menu")
        page.click("#clear")
        page.wait_for_selector("#intro")
        assert page.locator("#recent button").count() == 0
        assert not errors, errors
        browser.close()
        app.shutdown()


if __name__ == "__main__":
    check()
    print("Nuer application browser checks passed")
