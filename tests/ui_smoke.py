"""Actual browser smoke test; requires playwright install chromium."""
from playwright.sync_api import sync_playwright
import subprocess,sys,time,urllib.request,os
from pathlib import Path

def main():
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","fuzzy_lab.api:app","--host","127.0.0.1","--port","8765"])
    try:
        for i in range(100):
            try:
                urllib.request.urlopen("http://127.0.0.1:8765/health",timeout=1).close();break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            browser_path=os.environ.get("CHROMIUM_PATH")
            b=p.chromium.launch(**({"executable_path":browser_path} if browser_path else {}))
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
            screenshot_dir=Path(os.environ.get("FUZZY_SCREENSHOTS","/tmp/type2-ui"))
            screenshot_dir.mkdir(parents=True,exist_ok=True)
            page.locator('[data-tab="field"]').click()
            page.wait_for_function("document.querySelector('#field-status').textContent.startsWith('Complete')")
            assert page.locator("#field-table tbody tr").count()==14
            assert page.locator("#field-paired tbody tr").count()==8
            page.locator("#field-dataset").select_option("beijing")
            page.locator("#field-scenario").select_option("drift")
            page.locator("#field-metric").select_option("calibrated_coverage")
            assert page.locator("#field-folds tbody tr").count()==3
            with page.expect_download() as downloaded:
                page.locator("#field-export").click()
            assert downloaded.value.suggested_filename=="type2-field-evidence.csv"
            page.locator("#field-dataset").select_option("energy")
            page.locator("#field-scenario").select_option("gaussian")
            page.locator("#field-metric").select_option("rmse")
            page.screenshot(path=str(screenshot_dir/"field-desktop.png"),full_page=True)
            page.locator('[data-tab="alpha"]').click()
            page.locator("#runalpha").click()
            page.wait_for_function("document.querySelector('#alpha-status').textContent.startsWith('Complete')")
            assert page.locator("#alpha-table tbody tr").count()==33
            page.locator("#runcert").click()
            page.wait_for_function("document.querySelector('#cert-status').textContent.startsWith('Complete')")
            assert page.locator("#cert-table tbody tr").count()==2
            page.screenshot(path=str(screenshot_dir/"alpha-control-desktop.png"),full_page=True)
            page.locator('[data-tab="methods"]').click()
            assert page.get_by_text("Primary replication",exact=True).is_visible()
            assert not errors,errors
            mobile=b.new_page(viewport={"width":390,"height":844},is_mobile=True)
            mobile.goto("http://127.0.0.1:8765")
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            mobile.locator('[data-tab="field"]').click()
            mobile.wait_for_function("document.querySelector('#field-status').textContent.startsWith('Complete')")
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            mobile.screenshot(path=str(screenshot_dir/"field-mobile.png"),full_page=True)
            mobile.locator('[data-tab="alpha"]').click()
            mobile.locator("#runalpha").click()
            mobile.wait_for_function("document.querySelector('#alpha-status').textContent.startsWith('Complete')")
            assert mobile.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            b.close()
    finally:proc.terminate();proc.wait(timeout=10)
    print("Desktop and mobile browser smoke checks passed")
if __name__=="__main__":main()
