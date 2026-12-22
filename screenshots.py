"""Run the UI against a temporary library, never the user's documents."""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

def capture():
    url = "http://127.0.0.1:18765"
    with tempfile.TemporaryDirectory() as folder:
        proc = subprocess.Popen([sys.executable,"-m","uvicorn","api:app","--port","18765"],
            env=dict(os.environ,VM_DB=str(Path(folder)/"preview.db")))
        try:
            for _ in range(50):
                if proc.poll() is not None:
                    raise RuntimeError("Preview server exited")
                try:
                    with urllib.request.urlopen(url,timeout=1):
                        break
                except OSError:
                    time.sleep(.2)
            else:
                raise RuntimeError("Server timeout")
            Path("previews").mkdir(exist_ok=True)
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                page=browser.new_page(viewport={"width":1360,"height":925})
                page.set_default_timeout(15000)
                page.goto(url)
                page.get_by_text("Replica crash recovery",exact=True).click()
                page.wait_for_selector("#results .card")
                assert "recovery.md" in page.locator("#results .card").first.inner_text()
                page.screenshot(path="previews/search.png")
                page.select_option("#minimum","1")
                page.fill("#q","quorum election timeout milliseconds")
                page.click("#ask button.primary")
                page.get_by_text("passages below",exact=False).wait_for()
                assert page.locator("#results .card").count()==0
                page.select_option("#minimum","0")
                page.fill("#q","majority quorum")
                page.click("#ask button.primary")
                page.locator("#results summary").first.click()
                page.screenshot(path="previews/evidence.png")
                page.locator("[data-view=lab]").click()
                page.locator("#run").click()
                page.wait_for_selector("#charts .card")
                page.screenshot(path="previews/benchmark.png")
                page.set_viewport_size({"width":390,"height":844})
                for view in ["library","lab","search"]:
                    page.locator("[data-view="+view+"]").click()
                    page.screenshot(path="previews/mobile-"+view+".png")
                    assert page.evaluate("document.documentElement.scrollWidth")<=390
                browser.close()
        finally:
            proc.terminate()
            proc.wait(timeout=10)

if __name__=="__main__":
    capture()
