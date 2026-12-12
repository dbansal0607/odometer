"""Exercise the production console on a NEW, isolated Compose project only."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

parser=argparse.ArgumentParser()
parser.add_argument("--port",type=int,required=True)
parser.add_argument("--browser",default="msedge")
parser.add_argument("--screenshot",type=Path)
args=parser.parse_args()
base=f"http://127.0.0.1:{args.port}"
def get(path):
    with urlopen(base+"/api/"+path,timeout=10) as response: return json.load(response)

opening=get("dashboard")
assert opening["count"]==1 and opening["state"]=="OPEN" and opening["physical"]==3600000, "Use a fresh, isolated demo"
checkpoint=get("billing/current/anchor")
with sync_playwright() as driver:
    browser=driver.chromium.launch(channel=args.browser)
    page=browser.new_page(viewport={"width":1440,"height":960})
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    def visit(path,title):
        page.goto(base+"/"+path)
        expect(page.get_by_role("heading",name=title,exact=True)).to_be_visible()
        expect(page.get_by_text("Loading machine state…")).to_have_count(0)
        expect(page.locator("main [role=alert]")).to_have_count(0)
    def click(name):
        page.get_by_role("button",name=name,exact=True).click()
        expect(page.get_by_text("Processing…",exact=True)).to_have_count(0)
    visit("","Command centre")
    expect(page.get_by_text("$30.00",exact=True)).to_be_visible()
    if args.screenshot: page.screenshot(path=str(args.screenshot))
    visit("plans","Service plans")
    click("Activate CNC Care Pro")
    expect(page.get_by_role("link",name="Open Machine Studio")).to_be_visible()
    assert get("dashboard")["enrolled"]
    visit("contract","Service contract")
    visit("machine","Machine studio")
    click("Start spindle")
    page.get_by_label("Advance virtual time").select_option("600")
    click("Advance time")
    click("Emit signed reading")
    click("Disconnect")
    click("Advance time")
    assert get("dashboard")["calculation"]["minutes"]==10
    click("Reconnect")
    click("Emit signed reading")
    click("Stop spindle")
    assert get("dashboard")["calculation"]["minutes"]==20
    visit("trust","Trust playground")
    for label,reason in [("Unregistered signing key","SIGNATURE"),("Identical signed replay","IDENTICAL_REPLAY"),
                         ("Conflicting sequence","CONFLICTING_SEQUENCE"),("Counter rollback","ROLLBACK"),
                         ("Impossible runtime","IMPOSSIBLE_RUNTIME"),("Invoice amount mismatch","AMOUNT_MISMATCH"),
                         ("Disconnect and recover one active minute","VERIFIED")]:
        page.locator(".detail").filter(has_text=label).get_by_role("button").click()
        expect(page.get_by_role("status")).to_contain_text(reason)
    assert get("dashboard")["calculation"]["minutes"]==21
    visit("billing","Billing & evidence")
    click("Close period")
    expect(page.get_by_role("status")).to_contain_text("BOUNDARIES")
    click("Run 870-minute reference")
    expect(page.get_by_role("status")).to_contain_text("$43.50")
    assert not page.get_by_role("button",name="Reconcile Stripe").is_enabled()
    visit("buyer","Buyer invoice")
    bundle=get("billing/current/proof")
    assert bundle["identity"]==checkpoint["identity"]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for filename,body in [("anchor.json",checkpoint),("proof.json",bundle)]:
            (folder/filename).write_text(json.dumps(body))
        verifier=Path(__file__).resolve().parents[1]/"apps/api/proof.py"
        verified=subprocess.check_output([sys.executable,str(verifier),str(folder/"proof.json"),"--anchor",str(folder/"anchor.json")])
        assert json.loads(verified)["total_cents"]==4350
    for label,body in [("Trusted checkpoint",checkpoint),("Invoice proof",bundle)]:
        page.get_by_label(label).set_input_files({"name":"data.json","mimeType":"application/json","buffer":json.dumps(body).encode()})
    click("Verify files")
    expect(page.get_by_role("status")).to_contain_text("$43.50 verified")
    bundle["calculation"]["total_cents"]=1
    page.get_by_label("Invoice proof").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(bundle).encode()})
    click("Verify files")
    expect(page.get_by_role("status")).to_contain_text("PRICE")
    page.set_viewport_size({"width":390,"height":844})
    visit("","Command centre")
    click("Open menu")
    expect(page.get_by_role("link",name="Contract Studio")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    assert not errors, errors
    browser.close()
print("PASS: seven production routes, service enrollment, CNC controls, seven trust cases, boundary gate, signed reference, buyer proof, tamper rejection and mobile navigation")
