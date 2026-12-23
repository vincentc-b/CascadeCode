"""Additional production-widget render checks at desktop and narrow widths."""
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


def asset(name):
    path = "cascade/war_room/static/" + name
    data = (root / path).read_bytes() if revision == "working" else subprocess.check_output(
        ["git", "show", f"{revision}:{path}"], cwd=root)
    assets[path] = hashlib.sha256(data).hexdigest()
    return data.decode()


def capture(page, key, selector="#panel"):
    node = page.locator(selector)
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
        page = browser.new_page(viewport={"width": width, "height": 900}, color_scheme="dark")
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.route("**/*", lambda route: route.abort())
        page.set_content('<main id="panel"></main>')
        page.add_style_tag(content=asset("war_room.css"))
        for module in ("dependency_status_ui", "epic_plan_readiness_ui", "feature_readiness_ui",
                       "epic_close_review_ui", "branch_sync_ui", "audit_status_ui", "activation_dialog_ui"):
            page.add_script_tag(content=asset(module + ".js"))
        page.evaluate("""() => {
          const panel=document.querySelector('#panel');
          panel.appendChild(EpicPlanReadinessUi.renderPlanReadinessBar(document,
            {status:'planning',can_approve_plan:false,approve_disabled_reason:'missing_epic_manager_sign_off'},'epic_901').bar);
          panel.appendChild(FeatureReadinessUi.render(document,{explanation:{version:1,summary:'needs_action',primary_reason_code:'blocked',
            reasons:[{code:'blocked',message:'Awaiting verification',next_action:'Review dependency evidence'}]}},'feat_901_001'));
          const current=document.createElement('section');panel.appendChild(current);
          DependencyStatusUi.renderCurrentSummary(document,current,{outcome:'blocked',explanation:'Waiting for exact evidence',dependencies:[]});
          const row=document.createElement('section'),actions=document.createElement('div');panel.append(row,actions);
          EpicCloseReviewUi.append(document,row,actions,{close_stage:'blocked',blocker:{message:'Merge CI pending',retryable:false}},{});
          panel.appendChild(BranchSyncUi.renderBranchSyncSummary(document,{ok:false,reason:'dirty_index',guidance:'Inspect staged changes before retrying.'}));
          panel.appendChild(BranchSyncUi.renderRecoveryBlock(document,{ok:false,reason:'merge_conflict',merge_aborted:true}));
          const audit=document.createElement('section');panel.appendChild(audit);
          AuditStatusUi.render(audit,{snapshot:{state:'pending'},coverage:{by_status:{pending:2}}});
          const button=document.createElement('button'),status=document.createElement('p');
          button.textContent='Run health audit';status.setAttribute('role','status');panel.append(button,status);
          AuditStatusUi.bindRunControl({button,status,request:()=>new Promise(resolve=>window.finish=resolve)});
        }""")
        capture(page, f"{width}-readiness-health")
        page.get_by_role("button", name="Run health audit").focus()
        page.keyboard.press("Enter")
        pending = capture(page, f"{width}-health-pending")
        if revision == "working":
            assert pending["focus"]["tag"] == "P"
        page.evaluate("finish({body:{status:'admitted'}})")
        page.get_by_text("Health audit admitted.", exact=False).wait_for()
        capture(page, f"{width}-health-admitted")
        page.evaluate("""() => {
          const panel=document.querySelector('#panel');
          panel.innerHTML='<dialog><form><h2>Confirm Epic activation models</h2><p role="status"></p><label>Provider<select id="provider"></select></label><div id="roles" class="brief-role-selectors"></div><label><input type="checkbox" id="flex"> Flex mode for the whole team</label><p id="note"></p><div class="dialog-actions"><button type="submit">Confirm selection</button></div></form></dialog>';
          const dialog=panel.querySelector('dialog'),form=dialog.querySelector('form');
          const roles=ActivationDialogUi.ROLES;
          const defaults={models:Object.fromEntries(roles.map(r=>[r,'worker'])),reasoning:{},flex_mode:false};
          const inventory={work_id:'epic_901',document_revision:'a'.repeat(40),inventory_identity:'inventory-1',
            configuration_identity:'configuration-1',providers:[{id:'codex',display_name:'Codex',defaults,
            models:[{id:'worker',display_name:'Worker',reasoning:{override_levels:['high']}}]}]};
          const options={dialog,form,status:form.querySelector('[role=status]'),provider:form.querySelector('#provider'),
            roles:form.querySelector('#roles'),flex:form.querySelector('#flex'),flexNote:form.querySelector('#note'),
            submit:form.querySelector('button'),apiGet:async()=>inventory,
            apiPost:(path,payload)=>new Promise(resolve=>{window.activate=resolve;window.activationPayload=payload;})};
          return ActivationDialogUi.mount(options).open('epic_901');
        }""")
        capture(page, f"{width}-activation-ready", "dialog")
        page.get_by_role("button", name="Confirm selection").focus()
        page.keyboard.press("Enter")
        page.wait_for_function("window.activationPayload")
        pending = capture(page, f"{width}-activation-pending", "dialog")
        if revision == "working":
            assert pending["focus"]["tag"] == "P"
        page.evaluate("activate({body:{ok:false,reason:'fixture_refusal'}})")
        page.get_by_text("Activation failed: fixture_refusal").wait_for()
        capture(page, f"{width}-activation-refused", "dialog")
        observations[-1]["payload"] = page.evaluate("activationPayload")
        assert not errors, errors
        page.close()
    browser.close()
(output / "browser.json").write_text(json.dumps({"revision":revision,"assets":assets,
    "observations":observations,"screenshots":images},indent=2)+"\n")
