"""Browse the server's folders without adding a project until the user chooses Add."""
import json
import os

import pytest

from browser_ui import click, key, review_screenshots
from freehand import session
import test_web_e2e as e2e
import test_workbench as wb
from test_web_workbench import start

client = wb.client
chrome_page = e2e.chrome_page
URL = '/api/projects/folders'


def test_directory_pages_are_read_only_and_require_auth(client):
    root = client.hub.cwd
    (root / 'notes.txt').write_text('Not a folder')
    for i in range(103):
        (root / f'notes-{i:03d}').mkdir()
    before = session.read_settings()
    assert client.request(URL, {}, token=False)[0] == 403
    assert client.request(URL, {'path': str(root / 'notes.txt')})[0] == 400
    status, data = client.request(URL, {})
    assert status == 200
    assert data['path'] == str(root) and data['parent'] == str(root.parent)
    assert len(data['folders']) == 100 and data['more']
    status, rest = client.request(URL, {'path': str(root), 'after': data['folders'][-1]})
    assert status == 200 and not rest['more']
    assert data['folders'] + rest['folders'] == [f'notes-{i:03d}' for i in range(103)]
    assert session.read_settings() == before


@pytest.mark.skipif(os.name == 'nt', reason='symlinks require privileges on Windows')
def test_unreadable_links_do_not_hide_other_folders(client):
    root = client.hub.cwd
    (root / 'notes').mkdir()
    (root / 'linked').symlink_to(root / 'notes', target_is_directory=True)
    (root / 'loop').symlink_to('loop')
    locked = root / 'locked'
    (locked / 'inside').mkdir(parents=True)
    (root / 'denied').symlink_to(locked / 'inside', target_is_directory=True)
    locked.chmod(0)
    try:
        status, data = client.request(URL, {})
    finally:
        locked.chmod(0o755)
    assert status == 200, data
    assert {'linked', 'locked', 'notes'} <= set(data['folders'])
    assert 'loop' not in data['folders']


def open_browser(page, client):
    for name in ('Archive', 'Design notes', 'Projects'):
        (client.hub.cwd / name).mkdir()
    start(page, client, wb.create(client))
    page.set_viewport(1080, 740)
    click(page, '#add-project')
    page.wait_for("dialog.open && !!dialog.querySelector('input')")
    assert page.eval("!!dialog.querySelector('.project-folders')")
    page.wait_for("dialog.querySelectorAll('.project-child').length === 3")


def test_browse_up_cancel_and_add_a_project(client, chrome_page):
    page, root = chrome_page, client.hub.cwd
    open_browser(page, client)
    review_screenshots(page, 'project-folders')
    page.set_viewport(320, 540)
    assert page.eval('dialog.scrollWidth <= dialog.clientWidth')
    click(page, '.project-child')
    page.wait_for("dialog.querySelector('input').value.endsWith('Archive') && "
                  "!!dialog.querySelector('.project-parent')")
    click(page, '.project-parent')
    page.wait_for("dialog.querySelectorAll('.project-child').length === 3")
    page.set_viewport(1080, 740)
    click(page, 'dialog form > .row:last-child button:first-child')
    page.wait_for('!dialog.open')
    assert not session.read_settings().get('web_projects', {}).get('added')
    click(page, '#add-project')
    page.wait_for("dialog.querySelectorAll('.project-child').length === 3")
    click(page, '.project-child:last-child')
    page.wait_for("dialog.querySelector('input').value.endsWith('Projects') && !dialog.querySelector('.ink').disabled")
    click(page, 'dialog .ink')
    page.wait_for(f"view.cwd === {json.dumps(str(root / 'Projects'))} && !dialog.open")
    assert session.read_settings()['web_projects']['added'] == [str(root / 'Projects')]
    assert not page.exceptions


def test_late_listing_cannot_change_the_project_or_replace_typed_input(client, chrome_page):
    page, root = chrome_page, client.hub.cwd
    open_browser(page, client)
    page.eval('''{const original = api; api = async (path, body) => {
      const data = await original(path, body);
      if (path === '/api/projects/folders' && data.path.endsWith('Archive'))
        await new Promise(resolve => window.finishFirst = resolve);
      return data;
    }}''')
    click(page, '.project-child')
    page.wait_for('!!window.finishFirst')
    assert page.eval("dialog.querySelector('.ink').disabled")
    target = json.dumps(str(root / 'Design notes'))
    page.eval(f"{{const box = dialog.querySelector('input'); box.value = {target}; "
              "box.dispatchEvent(new Event('input')); box.focus()}")
    page.eval('finishFirst()')
    assert page.eval("dialog.querySelector('input').value") == str(root / 'Design notes')
    key(page, 'Enter')
    page.wait_for(f'view.cwd === {target} && !dialog.open')
    assert session.read_settings()['web_projects']['added'] == [str(root / 'Design notes')]


def test_invalid_path_can_be_corrected_without_adding_it(client, chrome_page):
    page = chrome_page
    open_browser(page, client)
    for path in (client.hub.cwd / 'missing', client.hub.cwd):
        page.eval(f"{{const box = dialog.querySelector('input'); box.value = {json.dumps(str(path))}; "
                  "box.dispatchEvent(new Event('input'))}")
        click(page, 'dialog form input + button')
        if not path.exists():
            page.wait_for("!!dialog.querySelector('.project-folders .warn')")
            assert page.eval("dialog.querySelector('.ink').disabled")
    page.wait_for("dialog.querySelectorAll('.project-child').length === 3")
    assert not session.read_settings().get('web_projects', {}).get('added')


def test_desktop_still_uses_the_native_folder_picker(client, chrome_page):
    page = chrome_page
    page.call('Page.addScriptToEvaluateOnNewDocument', {'source': '''
        window.picks = 0;
        window.freehandDesktop = {platform: 'win32', pickFolder: async () => { window.picks++; return null; }};
    '''})
    start(page, client, wb.create(client))
    click(page, '#add-project')
    page.wait_for('picks === 1')
    assert not page.eval('dialog.open')
    assert not session.read_settings().get('web_projects', {}).get('added')
