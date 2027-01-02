"""Offline text edits belong to this browser until the service acknowledges them."""
import argparse
import json

import pytest

from freehand import cli, server, workbench_state
import test_web_timeline as timeline

page = timeline.page


def test_default_web_port_is_reused_but_never_required(tmp_path, isolated_home, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    bound = []
    monkeypatch.setattr(server.ThreadingHTTPServer, "serve_forever", lambda self: bound.append(self.server_port))
    args = argparse.Namespace(daemon=False, background=False, port=0, no_open=True, json=False)
    for _ in range(2):
        assert cli.cmd_web(args) == 0
        capsys.readouterr()
    assert bound[0] == bound[1]
    busy, _ = server.make_server(tmp_path, bound[0])
    try:
        assert cli.cmd_web(args) == 0
        capsys.readouterr()
        assert bound[-1] != bound[0]
        args.port = bound[0]
        assert cli.cmd_web(args) == 1
    finally:
        busy.server_close()


@pytest.mark.parametrize("local, remote, expected", [
    ("新的文字", "old", "新的文字"), ("", "old", ""), ("local", "other", "local\n\nother"),
    ("", "other", "other"), ("same", "same", "same"),
])
def test_offline_edit_survives_reopening(page, local, remote, expected):
    key = page.eval("draftKey()")
    assert page.eval("setInput('old'); keepDraft(); saveDrafts(); freehandStorage.flush()")
    page.eval("""window.wasOffline = true; const online = window.fetch;
        window.fetch = (path, ...args) => path === '/api/workbench/state'
            ? Promise.reject(new Error('Offline')) : online(path, ...args)""")
    assert not page.eval(f"setInput({json.dumps(local)}); keepDraft(); saveDrafts(); freehandStorage.flush()")
    assert json.loads(workbench_state.read()['freehand.drafts'])[key] == 'old'
    workbench_state.patch({'freehand.drafts': {key: remote, 'unrelated': 'intact'}})
    page.call('Page.reload')
    page.wait_for("!window.wasOffline && typeof view !== 'undefined' && !!view.overview && draftReady")
    assert page.eval('input.value') == expected
    assert page.eval('freehandStorage.flush()')
    saved = json.loads(workbench_state.read()['freehand.drafts'])
    assert saved.get(key, '') == expected and saved['unrelated'] == 'intact'
    # A subsequent edit elsewhere must not resurrect the offline copy.
    workbench_state.patch({'freehand.drafts': {key: 'later'}})
    page.eval('window.beforeReload = true')
    page.call('Page.reload')
    page.wait_for("!window.beforeReload && typeof view !== 'undefined' && !!view.overview && draftReady")
    assert page.eval('input.value') == 'later'
