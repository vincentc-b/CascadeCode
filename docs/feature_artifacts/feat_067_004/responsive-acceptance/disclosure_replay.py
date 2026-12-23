"""Recheck the accepted responsive assertion against the real Board host.

Reuse the independent Task 005 synthetic HTTP fixture. Run from the candidate
checkout with PYTHONPATH=. and an output directory for the browser evidence.
"""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location(
    "host_replay", ROOT / "docs/feature_artifacts/feat_067_004/independent/host_replay.py"
)
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)


def geometry(page):
    return page.evaluate("""() => {
        const box = selector => {
            const r = document.querySelector(selector).getBoundingClientRect();
            return {x: r.x, y: r.y + window.scrollY, width: r.width};
        };
        return {board: box('#war-room-board'), context: box('#room-panels'),
                utilities: box('.side-panels'), documentWidth: document.documentElement.scrollWidth};
    }""")


def review_reads(fixture):
    return [record for record in fixture.requests if record['path'] == '/api/open-reviews']


def run(output):
    output.mkdir(parents=True, exist_ok=True)
    evidence = {
        'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'sources': host.qualified.source_hashes(),
        'fixture_sha256': host.qualified.digest(Path(host.__file__)),
        'test_sha256': host.qualified.digest(ROOT / 'tests/war_room/test_responsive_layout.py'),
        'cases': {},
    }
    with sync_playwright() as runtime:
        browser = runtime.chromium.launch(headless=True)
        evidence['chromium'] = browser.version
        for width in (1440, 720, 390):
            for activation in ('Enter', 'click'):
                key = f'{width}-{activation}'
                page = browser.new_page(viewport={'width': width, 'height': 900}, color_scheme='dark')
                fixture = host.HostFixture(page, 'board')
                try:
                    page.goto('http://fixture.invalid/war-room')
                    expect(page.locator('.dependency-review-panel').first).to_be_visible()
                    pane = page.locator('#open-reviews-pane')
                    summary = pane.locator('summary')
                    refresh = pane.locator('#btn-refresh-open-reviews')
                    expect(summary).to_be_visible()
                    assert not pane.evaluate('element => element.open')
                    expect(refresh).to_be_hidden()
                    assert review_reads(fixture) == []
                    before = geometry(page)
                    if activation == 'click':
                        summary.click()
                    else:
                        summary.focus()
                        expect(summary).to_be_focused()
                        page.keyboard.press('Enter')
                    assert pane.evaluate('element => element.open')
                    expect(refresh).to_be_visible()
                    expect(page.locator('#open-reviews-status')).to_have_text('0 open merge requests.')
                    expect(refresh).to_be_enabled()
                    assert review_reads(fixture) == [{'method': 'GET', 'path': '/api/open-reviews', 'status': 200}]
                    if activation == 'Enter':
                        expect(summary).to_be_focused()
                        page.keyboard.press('Tab')
                        expect(refresh).to_be_focused()
                    else:
                        refresh.focus()
                        expect(refresh).to_be_focused()
                    after = geometry(page)
                    for name in ('board', 'context', 'utilities'):
                        assert abs(after[name]['width'] - before[name]['width']) <= 0.5, (key, before, after)
                        assert abs(after[name]['x'] - before[name]['x']) <= 0.5, (key, before, after)
                    for state in (before, after):
                        assert state['documentWidth'] <= width
                        if width < 1240:
                            assert state['board']['y'] < state['context']['y'] < state['utilities']['y']
                            assert abs(state['board']['width'] - state['context']['width']) <= 0.5
                            assert abs(state['board']['width'] - state['utilities']['width']) <= 0.5
                        else:
                            assert state['context']['x'] < state['board']['x'] < state['utilities']['x']
                    fixture.capture(key + '-expanded', '#open-reviews-pane', output)
                    with page.expect_response(lambda response: response.url.endswith('/api/open-reviews')):
                        refresh.press('Enter')
                    expect(refresh).to_be_enabled()
                    expect(page.locator('#open-reviews-status')).to_have_text('0 open merge requests.')
                    assert len(review_reads(fixture)) == 2
                    assert all(record['method'] == 'GET' and record['status'] == 200 for record in review_reads(fixture))
                    assert not [record for record in fixture.requests if record['method'] != 'GET']
                    assert not fixture.errors, fixture.errors
                    evidence['cases'][key] = {
                        'initially_closed': True, 'initial_review_reads': 0, 'opened_review_reads': 1,
                        'refresh_visible_enabled_and_focused': True, 'keyboard_tab_to_refresh': activation == 'Enter',
                        'before': before, 'after': after, 'review_reads_after_refresh': review_reads(fixture),
                        'page_errors': fixture.errors, 'observations': fixture.snapshots,
                    }
                finally:
                    page.close()
        browser.close()
    evidence['screenshots'] = {p.name: host.qualified.digest(p) for p in output.glob('*.png')}
    (output / 'browser.json').write_text(json.dumps(evidence, indent=2) + '\n')
    print(f"{len(evidence['cases'])} production-host disclosure cases passed in Chromium {evidence['chromium']}")


if __name__ == '__main__':
    run(Path(sys.argv[1]))
