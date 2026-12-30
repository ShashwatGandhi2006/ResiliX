"""Optional Chromium workflow; writes screenshots to a caller-selected folder."""
import os,sys,time,tempfile,subprocess,socket,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with socket.socket() as sk:sk.bind(("127.0.0.1",0));port=sk.getsockname()[1]
url=f"http://127.0.0.1:{port}";shots=Path(os.getenv("RESILIX_SCREENSHOTS",tempfile.gettempdir()))
with tempfile.TemporaryDirectory() as tmp:
    proc=subprocess.Popen([sys.executable,"-m","backend.server"],cwd=ROOT,env={**os.environ,"RESILIX_PORT":str(port),"RESILIX_DATA":tmp},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(80):
            try:urllib.request.urlopen(url+"/api/health",timeout=1);break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Server unavailable")
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True,executable_path=os.getenv("CHROMIUM_PATH") or None,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1500,"height":1000});errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url);page.get_by_role("heading",name="Reliability command center").wait_for()
            page.screenshot(path=str(shots/"resilix-dashboard.png"),style="#toast{display:none!important}")
            page.get_by_role("button",name="Chaos lab").click();page.locator("#fkind").select_option("latency");page.locator("#fseverity").fill("70")
            page.get_by_role("button",name="Run controlled experiment").click();page.get_by_text("Experiment complete",exact=False).wait_for()
            page.screenshot(path=str(shots/"resilix-chaos.png"),style="#toast{display:none!important}")
            page.get_by_role("button",name="Recovery arena",exact=True).click();page.get_by_role("button",name="Compare all strategies").click();page.get_by_text("Comparison complete.",exact=True).wait_for()
            page.screenshot(path=str(shots/"resilix-arena.png"),style="#toast{display:none!important}")
            with page.expect_download() as dl:page.get_by_role("button",name="Export CSV").click()
            assert dl.value.suggested_filename=="resilix-comparison.csv"
            page.get_by_role("button",name="Architecture builder").click();page.get_by_role("button",name="Add service").click();page.get_by_text("Architecture validated.",exact=False).wait_for()
            page.locator("#nname").fill("Notification");page.get_by_role("button",name="Apply node changes").click();page.get_by_text("Architecture validated.",exact=False).wait_for()
            page.get_by_role("button",name="Validate & run").click();page.get_by_role("heading",name="Reliability command center").wait_for()
            page.get_by_role("button",name="Trace explorer").click();page.get_by_role("heading",name="Request trace explorer").wait_for()
            page.get_by_role("button",name="Incident replay").click();page.locator("[data-action=tick][data-index='20']").click();assert page.locator("#replayRange").input_value()=="20"
            page.get_by_role("button",name="Live proof",exact=True).click();page.get_by_role("button",name="Execute live drill").click();page.get_by_text("Live proof passed.",exact=True).wait_for()
            page.screenshot(path=str(shots/"resilix-live.png"),style="#toast{display:none!important}")
            page.get_by_role("button",name="Save experiment").click();page.locator("#expName").fill("Browser verification");page.get_by_role("button",name="Save snapshot").click();page.get_by_text("Experiment saved.",exact=True).wait_for()
            page.get_by_role("button",name="Experiments").click();page.get_by_text("Browser verification",exact=True).wait_for()
            page.get_by_role("button",name="Load",exact=True).click();page.get_by_role("heading",name="Reliability command center").wait_for()
            page.get_by_role("button",name="Experiments").click();page.get_by_text("Browser verification",exact=True).wait_for()
            page.on("dialog",lambda d:d.accept());page.get_by_role("button",name="Delete",exact=True).click();page.get_by_text("Experiment deleted.",exact=True).wait_for()
            assert not errors,errors
            browser.close()
            print("PASS: topology, fault injection, four policies, CSV export, node editing, trace, replay, live proof, save/load/delete")
    finally:proc.terminate();proc.wait(timeout=10)
