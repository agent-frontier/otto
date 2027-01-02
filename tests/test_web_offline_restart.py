"""A desktop action must still be reachable without the service it starts."""
import pytest

from browser_ui import click, review_screenshots
import test_web_e2e as e2e
import test_workbench as wb
from test_web_workbench import start

client = wb.client
chrome_page = e2e.chrome_page


@pytest.mark.parametrize('unavailable', ['settings', 'workbench/health', None])
def test_desktop_restart_from_settings(client, chrome_page, unavailable):
    page = chrome_page
    page.call('Page.addScriptToEvaluateOnNewDocument', {'source': '''
        window.restarts = 0;
        window.freehandDesktop = {platform: 'win32', restartService: async () => { window.restarts++; }};
    '''})
    start(page, client, wb.create(client))
    page.set_viewport(1120, 760)
    page.wait_for("Object.hasOwn(view, 'notify')")
    click(page, '#input')
    page.call('Input.insertText', {'text': 'Keep this draft'})
    if unavailable:
        page.eval("window.onlineFetch = fetch; window.fetch = (url, ...args) => "
                  f"String(url).includes('/api/{unavailable}') || String(url).includes('/api/workbench/state') "
                  "? Promise.reject(new TypeError('Offline')) "
                  ": onlineFetch(url, ...args)")
    click(page, '#settings')
    if unavailable == 'settings':
        page.wait_for("!!dialog.querySelector('.settings-retry')")
    else:
        click(page, '[data-tab=about]')
        page.wait_for("!!dialog.querySelector('.wb-error')" if unavailable else
                      "dialog.textContent.includes('Restart service')")
    assert page.eval("[...dialog.querySelectorAll('button')]"
                     ".filter(b => b.textContent === 'Restart service…').length") == 1
    if unavailable:
        review_screenshots(page, 'restart-' + unavailable.split('/')[-1])
    click(page, 'dialog .restart-service')
    click(page, 'dialog.stacked .row button:first-child')
    assert page.eval("restarts === 0 && dialog.open && input.value === 'Keep this draft'")
    click(page, 'dialog .restart-service')
    click(page, 'dialog.stacked .row .danger')
    page.wait_for('restarts === 1')
    assert page.eval("input.value === 'Keep this draft'")
    assert not page.exceptions
