"""Browser acceptance checks. Run from root with python -m tests.browser_flow."""

import json, os, tempfile, sqlite3, threading
from pathlib import Path
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
import app


def run():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app.worker(app.DEMO, app.example(), "Full")
    try:
        with tempfile.TemporaryDirectory() as folder, sync_playwright() as w:
            path = Path(folder) / "demo.sqlite"
            db = sqlite3.connect(path)
            db.execute("CREATE TABLE demo(email, created)")
            db.execute(
                "INSERT INTO demo VALUES ('browser-canary@example.invalid','2026-10-21')"
            )
            db.commit()
            db.close()
            browser = w.chromium.launch(
                executable_path=os.getenv("SCOPE_CHROMIUM"), args=["--disable-gpu"]
            )
            p = browser.new_page(viewport={"width": 1360, "height": 900})
            failures = []
            p.on("pageerror", lambda e: failures.append(str(e)))
            p.set_default_timeout(7000)
            p.goto("http://127.0.0.1:" + str(srv.server_port) + "/")

            def click(selector):
                p.locator(selector).first.click()

            def button(name):
                p.get_by_role("button", name=name, exact=True).first.click()

            def see(txt):
                p.get_by_text(txt, exact=False).first.wait_for()

            def nav(name):
                click('nav [data-v="' + name + '"]')

            see("Scan overview")
            for width in [360, 390, 768, 1024, 1440]:
                p.set_viewport_size({"width": width, "height": 910})
                p.wait_for_timeout(250)
                assert p.evaluate("document.body.scrollWidth<=innerWidth"), width
                if width == 390:
                    button("Show navigation")
                    nav("Overview")
            click('.legend [data-v="To fix"]')
            assert p.locator(".tableMain tbody tr").count() == 4
            p.fill("#query", "withdrawn")
            assert p.locator(".tableMain tbody tr").count() == 1
            click(".tableMain button")
            see("42 rows")
            p.select_option("#owner", "Legal")
            p.select_option("#work", "Investigating")
            button("Save assignment")
            see("Legal · Investigating")
            nav("Data inventory")
            click('[data-a="table"]')
            nav("Policy register")
            button("Edit & rescan")
            packet = json.loads(p.input_value("#regText"))
            packet["version"] = "Edited"
            p.fill("#regText", json.dumps(packet))
            button("Validate & rescan")
            see("Scan overview")
            button("Export report")
            for typ in ["CSV", "JSON"]:
                with p.expect_download() as d:
                    button("Download " + typ)
                body = Path(d.value.path()).read_text()
                assert (
                    "sample1@example.invalid" not in body
                    and "marketing" in body
                    and "Edited" in body
                )
            button("Close")
            nav("Scan history")
            assert p.locator("tbody tr").count() == 2
            nav("DPDP controls")
            see("Security safeguards")
            nav("Overview")
            button("New scan")
            p.fill("#file", str(path))
            p.fill("#label", "Test source")
            p.check("#consent")
            button("Test connection")
            see("Connected · 1")
            button("Start scan")
            see("Test source")
            assert "browser-canary" not in p.inner_text("body")
            see("Outside the data register")
            click(".type")
            button("Map field to policy")
            p.select_option("#map-decision", "prohibited")
            button("Apply & rescan")
            see("Storage prohibited")
            nav("Policy register")
            button("Edit & rescan")
            data = {
                "source": "Test source",
                "version": "v2",
                "fields": [
                    {
                        "table": "demo",
                        "column": "email",
                        "category": "Email",
                        "decision": "prohibited",
                    }
                ],
            }
            p.fill("#regText", json.dumps(data))
            button("Validate & rescan")
            see("Storage prohibited")
            click(".type")
            button("Rescan")
            see("0 new issues")
            nav("Overview")
            button("New scan")
            p.select_option("#engine", "Demo")
            p.select_option("#mode", "Quick")
            button("Start scan")
            see("Passes are withheld")
            assert not failures, failures
            browser.close()
            print(
                "Browser checks passed across five widths, demo and file scans, assignments, filters, policy edit, rescan, history and both exports."
            )
    finally:
        srv.shutdown()
        srv.server_close()


if __name__ == "__main__":
    run()
