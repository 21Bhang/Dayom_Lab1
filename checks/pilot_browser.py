"""Optional Playwright rehearsal with real weights and a disposable database."""

import os
import tempfile
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from pilot_store import records
from studio_server import models, server


def rehearse():
    with (
        tempfile.TemporaryDirectory() as folder,
        server(models(), 0) as app,
        sync_playwright() as pw,
    ):
        app.pilot.db = Path(folder) / "trial.db"
        threading.Thread(target=app.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        p = browser.new_page(viewport={"width": 1100, "height": 820})
        p.set_default_timeout(8000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("dialog", lambda dialog: dialog.accept())
        p.goto("http://" + app.host)

        def check_letters():
            p.fill("#prompt", "ŋ" * 799)
            letter = p.get_by_role("button", name="i̱", exact=True)
            letter.click()
            assert p.input_value("#prompt") == "ŋ" * 799
            assert "Shorten" in p.inner_text("#status")
            p.locator("#prompt").evaluate("t => t.setSelectionRange(798, 799)")
            letter.click()
            assert p.input_value("#prompt") == "ŋ" * 798 + "i̱"
            assert not p.inner_text("#status")
            p.wait_for_selector("#prompt:focus")
            p.fill("#prompt", "ɛ")
            p.get_by_role("button", name="Add a combining underline").click()
            assert p.input_value("#prompt") == "ɛ̱"
            p.fill("#prompt", "")

        check_letters()
        p.set_viewport_size({"width": 375, "height": 740})
        p.wait_for_selector("#menu")
        p.wait_for_selector("#prompt:focus")
        p.click("#menu")
        p.wait_for_selector("#closeSide:focus")
        assert p.get_attribute("#menu", "aria-expanded") == "true"
        assert p.locator("main").evaluate("node => node.inert")
        p.keyboard.press("Escape")
        p.wait_for_selector("#menu:focus")
        assert p.is_hidden("#panel")
        assert p.get_attribute("#menu", "aria-expanded") == "false"
        p.click("#menu")
        p.click("#new")
        p.wait_for_selector("#menu:focus")
        p.click("#menu")
        p.set_viewport_size({"width": 1100, "height": 820})
        p.wait_for_selector("main:not([inert])")
        assert p.get_attribute("#menu", "aria-expanded") == "false"

        # Switching modes before a first send must not discard marked text.
        recent = p.locator("#recent button")
        p.select_option("#mode", "v4")
        p.fill("#prompt", "Malɛ! Ji̱n puɔl?")
        p.select_option("#mode", "v5")
        assert p.input_value("#prompt") == ""
        p.fill("#prompt", "Ɣän")
        p.click("#new")
        assert recent.count() == 2
        recent.filter(has_text="Ji̱n").click()
        assert p.input_value("#mode") == "v4"
        assert p.input_value("#prompt") == "Malɛ! Ji̱n puɔl?"
        p.click("#send")
        p.wait_for_selector("article")
        assert recent.count() == 2
        assert recent.filter(has_text="Draft").count() == 1
        recent.filter(has_text="Ɣän").click()
        assert p.input_value("#prompt") == "Ɣän"
        p.fill("#prompt", "")
        assert recent.count() == 1
        p.fill("#prompt", "ɛ̱")
        p.click("#clear")
        p.wait_for_selector("#recent button", state="detached")
        assert not p.input_value("#prompt")
        p.click("a[href='/pilot']")

        def join():
            p.fill("#code", "P01")
            p.check("#agree")
            p.click("#join button")
            p.wait_for_selector("#visit")

        join()
        check_letters()
        for i in range(10):
            p.get_by_text(f"Task {i + 1} of 10", exact=True).wait_for()
            p.wait_for_selector("#prompt:focus")
            assert p.get_by_role("progressbar", name=f"Task {i + 1} of 10").count() == 1
            if i == 2:
                p.click("#pause")
                p.wait_for_selector("#join")
                join()
                p.set_viewport_size({"width": 375, "height": 740})
            if i == 4:
                p.click("#skip")
                continue
            for j in range(2):
                p.fill(
                    "#prompt",
                    ["Ɣän → Ɣän\npuɔ̱ny →" if i == 0 else "Malɛ!", "Kä guur?"][j],
                )
                p.click("#send")
                p.locator("article").nth(j * 2 + 1).wait_for()
                if p.is_visible("#rate"):
                    p.wait_for_selector("#rate:focus")
                    break
                p.wait_for_selector("#prompt:focus")
            if i == 0 and os.getenv("PREVIEW"):
                p.screenshot(path=os.environ["PREVIEW"])
            assert p.evaluate("document.body.scrollWidth<=innerWidth")
            p.click("#rate")
            assert p.locator("#scores select").count() == 9
            assert p.locator("#scores details").count() == j
            if j:
                assert p.locator("#scores details .reply").all_text_contents() == (
                    p.locator("#thread .reply").all_text_contents()[:2]
                )
                assert p.locator("#scores details b").all_text_contents() == [
                    "Reply A", "Reply B"
                ]
            for field in p.locator("#scores select").all():
                field.select_option(index=2)
            p.check("input[name=consent]")
            if i == 0:
                # Hold a single save, then simulate a recoverable storage failure.
                held = []
                p.route("**/pilot-api", lambda route: held.append(route), times=1)
                p.fill("textarea[name=correction]", "Ɣän")
                with p.expect_request("**/pilot-api"):
                    p.click("#save")
                p.wait_for_selector("#feedback[aria-busy=true]")
                assert p.locator("#feedback :enabled").count() == 0
                p.keyboard.press("Escape")
                assert p.is_visible("#modal")
                p.wait_for_selector("#save:disabled")
                held[0].fulfill(status=500, json={"error": "Retry save"})
                p.get_by_text("Retry save", exact=True).wait_for()
                assert p.input_value("textarea[name=correction]") == "Ɣän"
                assert p.is_checked("input[name=consent]")
                p.wait_for_selector("#save:focus")
            p.click("#save")
            p.wait_for_selector("#modal", state="hidden")
        p.wait_for_selector("#done")
        p.wait_for_selector("#reset:focus")
        rows = records(app.pilot.db)
        assert len(rows) == 10 and sum(r["status"] == "rate" for r in rows) == 9
        assert not errors, errors
        browser.close()
        app.shutdown()
        print("Pilot rehearsal passed")


if __name__ == "__main__":
    rehearse()
