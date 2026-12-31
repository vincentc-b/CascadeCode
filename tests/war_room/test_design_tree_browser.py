"""Module selection and unified diff navigation in design comparisons."""
from pathlib import Path

import pytest

from cascade.war_room.plan_comparison import _git_diff


def test_design_tree_and_change_navigation():
    playwright = pytest.importorskip('playwright.sync_api')
    assets = Path(__file__).parents[2] / 'cascade/war_room/static'
    context = '\n\n'.join('Unchanged paragraph ' + str(i) for i in range(60))
    before = '# Module\n\nOld first.\n\n' + context + '\n\nOld last.\n'
    after = before.replace('Old first.', 'New first.').replace('Old last.', 'New last.')
    designs = [
        {'path': 'pkg/core/DESIGN.md', 'patch': _git_diff(before, after, 3).decode(), 'state': 'changed'},
        {'path': 'pkg/new/DESIGN.md', 'patch': _git_diff('', '# New module\n', 3).decode(), 'state': 'added'},
        {'path': 'old/DESIGN.md', 'patch': _git_diff('# Retired\n', '', 3).decode(), 'state': 'removed'},
    ]
    comparison = {
        'state': 'draft', 'message': 'Committed branch preview',
        'current_revision': 'base', 'proposed_revision': 'head', 'designs': designs,
        'design_tree': [{'path': d['path'], 'state': d['state']} for d in designs]
        + [{'path': 'pkg/stable/DESIGN.md', 'state': 'unchanged'}],
    }
    with playwright.sync_playwright() as runtime:
        browser = runtime.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={'width': 1400, 'height': 900})
            page.set_content('<section id="review"></section>')
            page.add_style_tag(path=str(assets / 'plan_viewer.css'))
            page.add_script_tag(path=str(assets / 'vendor/marked.min.js'))
            page.add_script_tag(path=str(assets / 'plan_viewer.js'))
            page.evaluate('''comparison => PlanViewer.initPairedC4Review(
                {state: 'ready', views: [], resources: []},
                {document, host: document.getElementById('review'), comparison})''', comparison)
            page.locator('[data-review-tab="design"]').click()
            assert page.locator('.review-design-tree button').count() == 3
            assert page.locator('span[data-design-state="unchanged"]', has_text='stable').count() == 1
            assert page.locator('.review-design-changes h3').inner_text() == 'pkg/core/DESIGN.md'
            table = page.locator('.review-document-diff')
            assert table.count() == 1
            assert table.locator('code').all_text_contents()[1:6] == [
                ' # Module', ' ', '-Old first.', '+New first.', ' ',
            ]
            assert 'Unchanged paragraph 30' not in table.inner_text()
            next_change = page.get_by_role('button', name='Next change', exact=True)
            next_change.click()
            assert table.locator('.review-change-active code').inner_text().startswith('@@ -1,')
            next_change.click()
            assert page.locator('.review-change-navigation span').inner_text() == 'Change 2 of 2'
            next_change.click()
            assert page.locator('.review-change-navigation span').inner_text() == 'Change 1 of 2'
            page.get_by_role('button', name='Previous change', exact=True).click()
            assert page.locator('.review-change-navigation span').inner_text() == 'Change 2 of 2'
            page.locator('[data-design-path="old/DESIGN.md"]').click()
            assert table.locator('.review-diff-removed code').inner_text() == '-# Retired'
            page.locator('[data-design-path="pkg/new/DESIGN.md"]').click()
            assert table.locator('.review-diff-added code').inner_text() == '+# New module'
            page.set_viewport_size({'width': 390, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        finally:
            browser.close()
