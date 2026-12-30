"""Actual browser smoke test; requires playwright install chromium."""
from playwright.sync_api import sync_playwright
import subprocess,sys,time,urllib.request

def main():
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","fuzzy_lab.api:app","--host","127.0.0.1","--port","8765"])
    try:
        for i in range(100):
            try:
                urllib.request.urlopen("http://127.0.0.1:8765/health",timeout=1).close();break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            b=p.chromium.launch()
            page=b.new_page(viewport={"width":1440,"height":1000},accept_downloads=True)
            errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:8765")
            page.wait_for_function("document.querySelector('#health').textContent === 'Engine online'")
            page.locator("#runresearch").click()
            page.wait_for_function("document.querySelector('#research-status').textContent.startsWith('Complete')",timeout=60000)
            assert page.locator("#resulttable tbody tr").count()==36
            with page.expect_download() as download:
                page.locator("#downloadtest").click()
            assert download.value.suggested_filename=="type2-heldout-test.csv"
            for name,run,status,selector in [("fou",None,None,"#rulestable tbody tr"),("reducers","runreducers","reducer-status","#reducertable tbody tr"),("extended","runextended","extended-status","#extendedtable tbody tr"),("control","runcontrol","control-status","#controltable tbody tr")]:
                page.locator(f'[data-tab="{name}"]').click()
                if run:
                    page.locator("#"+run).click()
                    page.wait_for_function(f"document.querySelector('#{status}').textContent.startsWith('Complete')",timeout=120000)
                page.locator(selector).first.wait_for(timeout=30000)
            page.locator('[data-tab="methods"]').click()
            assert page.get_by_text("Primary replication",exact=True).is_visible()
            assert not errors,errors
            mobile=b.new_page(viewport={"width":390,"height":844},is_mobile=True)
            mobile.goto("http://127.0.0.1:8765")
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            b.close()
    finally:proc.terminate();proc.wait(timeout=10)
    print("Desktop and mobile browser smoke checks passed")
if __name__=="__main__":main()
