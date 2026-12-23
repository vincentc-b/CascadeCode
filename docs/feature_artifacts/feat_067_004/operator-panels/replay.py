"""Offline dependency and operator widget replay with actual JS and CSS."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("baseline", root / "docs/feature_artifacts/feat_067_003/browser/replay.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)
revision, output = sys.argv[1], Path(sys.argv[2])
output.mkdir(parents=True, exist_ok=False)
assets, observations, images = {}, [], {}


def source(name):
    path = "cascade/war_room/static/" + name
    data = (root / path).read_bytes() if revision == "working" else subprocess.check_output(
        ["git", "show", f"{revision}:{path}"], cwd=root)
    assets[path] = hashlib.sha256(data).hexdigest()
    return data.decode()


def capture(page, key):
    node = page.locator("#panel")
    result = node.evaluate(baseline.MEASURE)
    result["key"] = key
    observations.append(result)
    path = output / f"{key}.png"
    node.screenshot(path=path, animations="disabled")
    images[path.name] = baseline.digest(path)
    return result


with sync_playwright() as runtime:
    browser = runtime.chromium.launch()
    for width in (1440, 390):
        for scheme in ("dark", "light"):
            key = f"{width}-{scheme}"
            page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme=scheme)
            page.route("**/*", lambda route: route.abort())
            page.set_content('<main id="panel"></main>')
            for css in ("plan_viewer.css", "dependency_review.css"):
                page.add_style_tag(content=source(css))
            for js in ("dependency_review_ui", "brief_defaults_ui", "provider_recovery_dialog_ui", "open_reviews_pane"):
                page.add_script_tag(content=source(js + ".js"))
            page.evaluate("""data => {
                window.panel = document.querySelector('#panel');
                window.calls = [];
                window.draw = projection => DependencyReviewUi.renderInto(document,panel,projection,{
                    post:(path,payload) => {
                        calls.push({path,payload});
                        return new Promise((resolve,reject) => {window.finish=resolve;window.refuse=reject;});
                    }});
                draw(data);
            }""", baseline.populated)
            capture(page, key + "-dependency")
            retry = page.get_by_role("button", name="Retry verification")
            retry.focus()
            page.keyboard.press("Enter")
            page.get_by_text("Requesting a same-run dependency recheck…").wait_for()
            assert retry.is_disabled()
            assert page.get_by_role("button", name="Approve selected installations").is_enabled()
            pending = capture(page, key + "-pending")
            page.evaluate("refuse(new Error('Fixture verification refused.'))")
            page.get_by_text("Fixture verification refused.").wait_for()
            capture(page, key + "-refused")
            retry.focus()
            page.keyboard.press("Enter")
            page.get_by_text("Requesting a same-run dependency recheck…").wait_for()
            page.evaluate("projection => finish({dependency_status:projection,continuation:{ready:false}})", baseline.populated)
            page.get_by_text("Verification is still blocked.", exact=False).wait_for()
            retried = capture(page, key + "-retried")
            calls = page.evaluate("calls")
            assert calls[0] == calls[1]
            if revision == "working":
                assert pending["focus"]["tag"] == "P" and retried["focus"]["tag"] == "P"
                assert page.locator(".dependency-review-feedback").evaluate(
                    "el => Math.abs(el.getBoundingClientRect().bottom - el.parentElement.querySelector('.dependency-review-controls').getBoundingClientRect().top)") < 40
            observations[-1]["requests"] = calls
            page.evaluate("data => draw(data)", baseline.incomplete)
            capture(page, key + "-declaration")
            page.evaluate("""({inventory,saved}) => {
              panel.className=''; panel.replaceChildren();
              const selection=ProviderRecoveryDialogUi.initialSelection(inventory,saved,'epic');
              window.renderRoles=()=>BriefDefaultsUi.renderRoleSelectors(panel,inventory,{},selection,
                {onChange:()=>renderRoles()},{roles:['epic_manager','epic_architect']});
              renderRoles();
            }""", {"inventory": baseline.INVENTORY, "saved": baseline.RECOVERY["provider_recovery"]["selection"]})
            page.locator("select[data-role=epic_manager][data-kind=model]").focus()
            page.evaluate("renderRoles()")
            settings = capture(page, key + "-settings")
            if revision == "working":
                assert settings["focus"]["tag"] == "SELECT"
            page.evaluate("""() => {
                panel.replaceChildren();
                const list=document.createElement('ul');panel.appendChild(list);
                const review={id:'feat_901_001',context:{epic_id:'epic_901',feature_title:'Review renderer integration'},
                  state:'open',accountable_feature_id:null,periodic_check:{recheck_token:'fixture-token'}};
                window.renderReviews=pending=>OpenReviewsPane.renderOpenReviews({reviews:[review]},list,{
                  onRecheck:()=>renderReviews(true),recheckPending:{[review.id]:pending},
                  recheckResults:{[review.id]:pending?'Requesting authenticated observation…':'Recheck: waiting'}});
                renderReviews(false);
            }""")
            page.get_by_role("button", name="Recheck now").focus()
            page.keyboard.press("Enter")
            review = capture(page, key + "-review-pending")
            if revision == "working":
                assert review["focus"]["tag"] == "P"
            page.evaluate("renderReviews(false)")
            capture(page, key + "-review-result")
            page.close()
    browser.close()
(output / "browser.json").write_text(json.dumps({"revision":revision,"assets":assets,
    "observations":observations,"screenshots":images},indent=2)+"\n")
