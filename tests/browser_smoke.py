"""Optional end-to-end test. Install playwright and its Chromium browser first."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    port = sock.getsockname()[1]
url = f"http://127.0.0.1:{port}"
with tempfile.TemporaryDirectory() as d:
    process = subprocess.Popen([sys.executable,str(root/"app.py"),"--port",str(port),"--db",str(Path(d)/"test.db")])
    try:
        for i in range(50):
            try:
                urllib.request.urlopen(url,timeout=1).close()
                break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError("Demo server did not start")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
            errors = []
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(url)
            page.wait_for_function("document.querySelector('#active').textContent==='6'")
            assert page.locator("#rows tr").count()==8
            page.click("#new")
            page.locator("input[name=title]").fill("Incident de test navigateur")
            page.locator("input[name=assignee]").fill("Équipe QA")
            page.click("#save")
            page.wait_for_function("document.querySelector('#active').textContent==='7'")
            page.fill("#search","Incident de test navigateur")
            assert page.locator("#rows tr").count()==1
            page.locator(".edit").click()
            page.locator("select[name=status]").select_option("Résolu")
            page.click("#save")
            page.wait_for_function("document.querySelector('#active').textContent==='6'")
            assert "Résolu" in page.locator("#rows").inner_text()
            with page.expect_download() as download:
                page.click("#export")
            assert download.value.suggested_filename=="infratrack-incidents.csv"
            page.reload()
            page.wait_for_function("document.querySelector('#rows').children.length===9")
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors,errors
            browser.close()
        print("Browser smoke test passed")
    finally:
        process.terminate()
        process.wait(timeout=5)
