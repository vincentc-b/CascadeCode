import json, sys, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
sys.path.insert(0,str(Path.cwd()/'docs/feature_artifacts/feat_067_004/keyboard-lens-verification'))
from probe import Board
out=Path(sys.argv[1]); out.mkdir()
cases=[]
with sync_playwright() as runtime:
    browser=runtime.chromium.launch()
    for width in (1440,390):
        page=browser.new_page(viewport={'width':width,'height':900})
        fixture=Board(page,False)
        page.goto('http://fixture.invalid/war-room',wait_until='domcontentloaded',timeout=60000)
        def row(id): return page.locator(f'[data-id="{id}"].board-row')
        control=row('feat_921').get_by_role('button',name='Show tasks for feat_921',exact=True)
        expect(control).to_be_visible(timeout=60000)
        expect(row('task_921')).to_have_count(0)
        control.focus()
        page.keyboard.press('Shift+Tab')
        page.keyboard.press('Tab')
        expect(control).to_be_focused()
        page.keyboard.press('Enter')
        expect(control).to_have_attribute('aria-pressed','true')
        expect(row('task_921')).to_be_visible(timeout=60000)
        expect(control).to_be_focused()
        screenshot=out/f'k1-{width}.png'
        page.screenshot(path=str(screenshot),timeout=60000)
        geometry=control.evaluate('el => ({focused: el===document.activeElement, focusVisible:el.matches(":focus-visible"),doc:document.documentElement.scrollWidth,viewport:innerWidth})')
        assert geometry['focused'] and geometry['focusVisible'] and geometry['doc']==width
        page.keyboard.press('Space')
        expect(control).to_have_attribute('aria-pressed','false')
        expect(row('task_921')).to_have_count(0,timeout=60000)
        expect(control).to_be_focused()
        assert not [r for r in fixture.requests if r['method']=='POST']
        cases.append({'viewport':width,'geometry':geometry,'requests':fixture.requests,'screenshot_sha256':hashlib.sha256(screenshot.read_bytes()).hexdigest(),'browser':browser.version})
        page.close()
    browser.close()
(out/'browser.json').write_text(json.dumps(cases,indent=2)+'\n')
