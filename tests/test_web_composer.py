"""Composer intent is explicit: steer now or wait for a separate turn, with the keys beside the input."""
from __future__ import annotations

import json

import pytest

import browser_ui as ui
import test_web_timeline as timeline
from otto import session

page = timeline.page


def test_enter_steers_and_modified_enter_queues_without_breaking_ime_or_newlines(page):
    page.eval("window.intents = []; window.originalSend = send; send = mode => intents.push(mode)")
    page.eval("$('input').focus()")
    ui.key(page, "Enter")
    ui.key(page, "Enter", modifiers=4)
    ui.key(page, "Enter", modifiers=2)
    assert page.eval("intents") == ["steer", "queue", "queue"]
    page.eval("$('input').dispatchEvent(new KeyboardEvent('keydown', "
              "{key:'Enter',isComposing:true,bubbles:true,cancelable:true}))")
    ui.key(page, "Enter", modifiers=8)
    assert page.eval("intents.length") == 3
    assert "\n" in page.eval("$('input').value")
    page.eval("send = originalSend")


@pytest.mark.parametrize(("prefix", "newline"), [("", "\n"), ("1. ", "\n2. ")])
def test_shift_enter_keeps_the_last_line_of_a_wrapped_draft_in_view(page, prefix, newline):
    draft = prefix + "A paragraph that wraps across many lines. " * 100
    page.eval("input.focus()")
    page.call("Input.insertText", {"text": draft})
    page.eval("input.scrollTop = input.scrollHeight")
    assert page.eval("input.scrollTop > 0")
    ui.key(page, "Enter", modifiers=8)
    assert page.eval("input.value") == draft + newline
    assert page.eval("input.selectionStart === input.value.length")
    assert page.eval("input.scrollHeight - input.clientHeight - input.scrollTop") <= 1
    if prefix:
        ui.key(page, "Enter", modifiers=8)  # End the list without losing the blank line.
        assert page.eval("input.value") == draft + "\n"
        assert page.eval("input.scrollHeight - input.clientHeight - input.scrollTop") <= 1


def test_shift_enter_in_the_middle_of_a_long_list_keeps_the_edit_in_view(page):
    before, after = "- item\n" * 40 + "- split", " here\n" + "- item\n" * 40
    page.eval("input.focus()")
    page.call("Input.insertText", {"text": before + after})
    page.eval(f"input.setSelectionRange({len(before)}, {len(before)})")
    top = page.eval("input.scrollTop = Math.round((input.scrollHeight - input.clientHeight) / 2)")
    ui.key(page, "Enter", modifiers=8)
    assert page.eval("input.value") == before + "\n- " + after
    assert page.eval("input.selectionStart") == len(before) + 3
    assert abs(page.eval("input.scrollTop") - top) <= 1


def test_busy_composer_explains_both_intents_and_the_transport_fallback(page):
    page.eval("setState({busy:true,steer:true,project:null}); hint()")
    assert "Enter steers" in page.eval("$('hint').textContent")
    assert "Enter queues" in page.eval("$('hint').textContent")
    page.eval("setState({busy:true,steer:false,project:null}); hint()")
    assert "next step" in page.eval("$('hint').textContent")
    assert "Enter queues" in page.eval("$('hint').textContent")
    page.eval("setState(null)")


def test_new_conversation_uses_a_large_logo_and_readable_tagline_in_default_dark(page):
    assert page.eval("document.documentElement.dataset.theme") == "dark"
    page.eval("view.overview.ready = true; log.replaceChildren(welcome())")
    page.wait_for("log.querySelector('.welcome-brand img.on-dark').naturalWidth > 0")
    assert page.eval("log.querySelector('.welcome-brand img.on-dark').getBoundingClientRect().width") >= 250
    assert page.eval("log.querySelector('.welcome-tagline').innerText") == "A goal, not a script."
    assert page.eval("log.querySelector('.welcome-brand img.on-dark').alt") == "Otto"
    ui.review_screenshots(page, "welcome-composer")


def test_welcome_logo_arrives_once_and_leaves_the_still_page(page):
    page.call("Emulation.setEmulatedMedia",
              {"features": [{"name": "prefers-reduced-motion", "value": "no-preference"}]})
    page.eval("Object.defineProperty(navigator, 'webdriver', {get: () => false}); window.clock_ = 0;"
              "performance.now = () => clock_; view.overview.ready = true; log.replaceChildren(welcome());"
              "window.animations = () => [...log.querySelectorAll('.welcome-brand,.welcome-tagline')]"
              ".flatMap(el => el.getAnimations()); animations().forEach(a => {a.pause(); a.currentTime = 150})")
    assert page.eval("animations().length") == 2
    assert page.eval("getComputedStyle(log.querySelector('.welcome-tagline')).opacity") == "0"
    transform = "getComputedStyle(log.querySelector('.welcome-brand')).transform"
    first = page.eval(transform)
    assert first != "none"
    page.eval("clock_ = 150; log.replaceChildren(welcome());"
              "animations().forEach(a => {a.pause(); a.currentTime = 0})")
    assert page.eval(transform) == first
    page.eval("animations().forEach(a => a.finish())")
    assert page.eval(transform) == "none"
    assert page.eval("getComputedStyle(log.querySelector('.welcome-tagline')).opacity") == "1"
    page.eval("log.replaceChildren(welcome(true))")
    page.eval("document.documentElement.classList.add('splashing'); log.append(welcome());"
              "document.documentElement.classList.remove('splashing')")
    page.call("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]})
    page.eval("log.append(welcome())")
    assert page.eval("animations().length") == 0
    assert not page.exceptions


def test_bus_logo_fits_the_viewbox_and_remains_visible_at_favicon_size(page):
    result = page.eval("""Promise.all(['logo-on-dark.svg', 'logo-on-light.svg', 'favicon.svg'].map(async name => {
      const svg = new DOMParser().parseFromString(await (await fetch('/'+name)).text(), 'image/svg+xml').documentElement;
      document.body.append(svg);
      const b = svg.getBBox(), v = svg.viewBox.baseVal;
      svg.remove();
      const icon = new Image();
      icon.src = name;
      await icon.decode();
      const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
      ctx.drawImage(icon, 0, 0, 16, 16);
      const pixels = ctx.getImageData(0, 0, 16, 16).data;
      return b.width > 0 && b.height > 0 && b.x >= 0 && b.y >= 0 &&
        b.x + b.width <= v.width && b.y + b.height <= v.height &&
        pixels.some((value, i) => i % 4 === 3 && value > 0);
    }))""")
    assert result == [True, True, True]


@pytest.mark.parametrize("size", [16, 32])
def test_bus_logo_keeps_distinct_windows_and_wheels_on_the_favicon_tile(page, size):
    # An opaque tile still has nontransparent pixels if the whole bus disappears.
    result = page.eval("""(async size => {
      const icon = new Image();
      icon.src = 'favicon.svg';
      await icon.decode();
      const ctx = document.createElement('canvas').getContext('2d');
      ctx.drawImage(icon, 0, 0, size, size);
      const pixels = ctx.getImageData(0, 0, size, size).data;
      const amber = pixels.some((r, i) => i %% 4 === 0 && r > 200 && pixels[i+1] > 100 && pixels[i+2] < 120);
      function inkRuns(height) {
        const y = Math.floor(size * height);
        let row = '';
        for (let x = size / 8; x < 7 * size / 8; x++) {
          const i = 4 * (y * size + x);
          row += pixels[i+3] > 128 && pixels[i] < 128 ? '#' : ' ';
        }
        return (row.match(/#+/g) || []).length;
      }
      return {amber, windows: inkRuns(.4), wheels: inkRuns(.66)};
    })(%d)""" % size)
    # The long bus keeps its row of windows apart and both wheels distinct, even at 16 px.
    assert result["amber"] and result["windows"] >= 4 and result["wheels"] == 2, result


def test_a_steer_receipt_does_not_remove_an_earlier_queued_followup(page):
    page.eval("view.waiting = ['later', 'now'].map(text => {"
              "const n=el('div','note queued',text); n.dataset.text=text; log.append(n); return n;})")
    page.eval("showEvent({type:'user',text:'now',queued:true})")
    assert page.eval("view.waiting.map(n => n.dataset.text)") == ["later"]
    assert page.eval("view.waiting[0].isConnected")


def test_a_queued_note_survives_the_current_turn_and_is_removed_when_its_own_turn_starts(page):
    page.eval("const n=el('div','note queued','later'); n.dataset.text='later'; n.dataset.mode='queue';"
              "log.append(n); view.waiting=[n]")
    page.eval("showEvent({type:'turn_end',status:'replied'})")
    assert page.eval("view.waiting.length === 1 && view.waiting[0].isConnected")
    page.eval("showEvent({type:'user',text:'later',n:1})")
    assert page.eval("view.waiting.length") == 0


def test_failed_turn_returns_queued_text_and_images_to_the_composer(page):
    page.eval("showEvent({type:'returned',texts:['later'],images:[{name:'shot.png',data:'aGVsbG8='}]})")
    assert page.eval("$('input').value") == "later"
    assert page.eval("view.images[0].data") == "aGVsbG8="
    assert page.eval("document.querySelector('#thumbs img').src.startsWith('data:image/')")
    assert "back in the input" in page.eval("$('notice').textContent")


@pytest.mark.parametrize("busy", [False, True])
def test_old_backend_cannot_silently_turn_queue_into_steer(page, busy, tmp_path):
    session.set_trust(tmp_path, True)
    page.eval("api('/api/sessions', {}).then(made => openSession(made.id)).then(() => true)")
    page.eval("delete view.overview.message_modes; "
              f"setState({{...view.state,busy:{str(busy).lower()}}}); "
              "input.value='wait until the turn ends'; "
              "view.images=[{name:'shot.png',data:'aGVsbG8=',url:'data:image/png;base64,aGVsbG8='}]; "
              "view.files=[{name:'notes.txt',path:'/tmp/notes.txt'}]; drawThumbs(); "
              "window.sentRequests=[]; window.composerApi=api; "
              "api=async (path, body) => { if (!path.endsWith('/message')) return composerApi(path, body); "
              "sentRequests.push({path,body}); return {result:'queued'}; }")
    try:
        page.eval("send('queue').then(() => true)")
        assert page.eval("sentRequests") == []
        assert page.eval("input.value") == "wait until the turn ends"
        assert page.eval("view.images.length === 1 && view.files.length === 1 && !view.sending")
        assert "message has not been sent" in page.eval("$('notice').textContent")
        assert "restart the local service" in page.eval("$('notice').textContent")
    finally:
        page.eval("api=composerApi")


@pytest.mark.parametrize("mode,supported", [("steer", True), ("queue", True), ("steer", False)])
def test_composer_sends_explicit_intent_and_keeps_old_backend_steering(page, mode, supported, tmp_path):
    session.set_trust(tmp_path, True)
    page.eval("api('/api/sessions', {}).then(made => openSession(made.id)).then(() => true)")
    page.eval("setState({...view.state,busy:true}); "
              "input.value='follow up'; window.sentRequests=[]; window.composerApi=api; "
              "api=async (path, body) => { if (!path.endsWith('/message')) return composerApi(path, body); "
              "sentRequests.push({path,body}); showEvent({type:'queue_changed',state:{...view.state,"
              "queued_messages:[{id:'q1',text:body.text,mode:body.mode,images:[]}]}}); return {result:'queued'}; }")
    if not supported:
        page.eval("delete view.overview.message_modes")
    try:
        page.eval(f"send('{mode}').then(() => true)")
        assert page.eval("sentRequests.length") == 1
        assert page.eval("sentRequests[0].body.mode") == mode
        assert page.eval("input.value") == ""
        assert page.eval("view.waiting[0].dataset.mode") == mode
    finally:
        page.eval("api=composerApi")


@pytest.fixture()
def queued_session(page, tmp_path, monkeypatch):
    from otto.control import Controller

    session.set_trust(tmp_path, True)
    controllers = []
    original = Controller.__init__

    def capture(self, *args, **kwargs):
        original(self, *args, **kwargs)
        controllers.append(self)

    monkeypatch.setattr(Controller, "__init__", capture)
    sid = page.eval("api('/api/sessions', {}).then(made => made.id)")
    controller = controllers[-1]
    controller.agent.journal("user", text="Initial request")
    controller.agent.journal("assistant", text="Working on the initial request.")
    controller.mine()  # Fixture setup is not an external edit that should redraw the page during a click.
    controller.busy = True
    page.eval(f"openSession({json.dumps(sid)}).then(() => true)")
    try:
        yield controller
    finally:
        controller.busy = False


def queue_text(page, text):
    page.eval(f"input.value={json.dumps(text)}; send('queue').then(() => true)")
    page.wait_for("view.waiting.length > 0")


def test_pending_message_stays_below_streaming_work_and_expands_full_text(page, queued_session):
    text = "A further question:\n\nSecond paragraph, including <script>literal text</script>.\nLast line."
    queue_text(page, text)
    page.eval("window.originalWaiting=view.waiting[0]; "
              "show({type:'assistant',text:'Another progress message'}); "
              "show({type:'tool_start',name:'bash',args:{command:'echo hi'}}); "
              "show({type:'tool_end',name:'bash',output:'hi',ok:true}); "
              "show({type:'assistant',text:'More progress'}); "
              "show({type:'turn_end',status:'replied',summary:''})")
    assert page.eval("view.waiting[0] === originalWaiting && !log.contains(originalWaiting)")
    assert page.eval("$('outbox').contains(originalWaiting) && !$('outbox').hidden")
    assert page.eval("$('outbox').getBoundingClientRect().bottom <= $('composer').getBoundingClientRect().top")
    assert page.eval("!originalWaiting.querySelector('details').open")
    assert page.eval("getComputedStyle($('outbox')).borderTopWidth") == "0px"
    assert page.eval("getComputedStyle($('outbox')).backgroundColor") == "rgba(0, 0, 0, 0)"
    assert page.eval("!originalWaiting.querySelector('.queue-label')")
    assert page.eval("originalWaiting.querySelector('.queue-preview').checkVisibility()")
    # The larger chevron once set the row's baseline, pushing "take back" below the preview text.
    middles = page.eval("[originalWaiting.querySelector('.queue-preview'), originalWaiting.querySelector('.link'),"
                        " originalWaiting.querySelector('summary')]"
                        ".map(n => { const r = n.getBoundingClientRect(); return r.top + r.height / 2; })")
    assert max(middles) - min(middles) <= 1
    ui.click(page, "#outbox summary")
    assert page.eval("!originalWaiting.querySelector('.queue-preview').checkVisibility()")
    assert page.eval("originalWaiting.querySelector('details').open")
    assert page.eval("originalWaiting.querySelector('.queue-body').textContent") == text
    assert page.eval("!originalWaiting.querySelector('script')")
    page.eval("originalWaiting.querySelector('summary').focus(); setState({...view.state})")
    assert page.eval("document.activeElement === originalWaiting.querySelector('summary')")
    assert page.eval("originalWaiting.querySelector('details').open")
    ui.review_screenshots(page, "queue-expanded")
    page.set_viewport(390, 844)
    assert page.eval("$('outbox').scrollWidth <= $('outbox').clientWidth")
    assert page.eval("originalWaiting.querySelector('.queue-body').getBoundingClientRect().height > 0")
    ui.review_screenshots(page, "queue-mobile")
    ui.click(page, "#outbox summary")
    assert page.eval("!originalWaiting.querySelector('details').open")
    assert page.eval("originalWaiting.querySelector('.queue-preview').checkVisibility()")
    assert page.eval("!originalWaiting.querySelector('.queue-body').checkVisibility()")


def test_switching_conversations_and_reloading_restores_authoritative_queue(page, queued_session):
    controller = queued_session
    text = "Keep waiting\nThis full message must survive navigation."
    queue_text(page, text)
    queue_id = page.eval("view.waiting[0].dataset.id")
    sid = controller.dir.name
    page.eval("api('/api/sessions', {}).then(made => openSession(made.id)).then(() => true)")
    assert page.eval("$('outbox').hidden && view.waiting.length === 0")
    page.eval(f"openSession({json.dumps(sid)}).then(() => true)")
    assert page.eval("view.waiting.map(n => n.dataset.id)") == [queue_id]
    assert page.eval("view.waiting[0].dataset.text") == text
    assert controller.state()["queued_messages"][0]["id"] == queue_id
    page.navigate(page.eval("location.href"))
    page.wait_for("view.waiting.length === 1")
    assert page.eval("view.waiting[0].dataset.id") == queue_id
    ui.click(page, "#outbox summary")
    assert page.eval("document.querySelector('#outbox .queue-body').textContent") == text


def test_restored_queue_can_take_back_exact_duplicate_with_files_and_images(page, queued_session, tmp_path):
    controller = queued_session
    png = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII="
    file = tmp_path / "notes.txt"
    file.write_text("Notes")
    page.eval(f"view.files=[{{name:'notes.txt',path:{json.dumps(str(file))}}}]; "
              f"view.images=[{{name:'shot.png',data:'{png}',url:'data:image/png;base64,{png}'}}]")
    queue_text(page, "identical")
    first = controller.state()["queued_messages"][0]
    controller.send(first["text"], mode="queue")
    page.wait_for("view.waiting.length === 2")
    second_id = controller.state()["queued_messages"][1]["id"]
    page.eval("clearSession()")
    page.eval(f"openSession({json.dumps(controller.dir.name)}).then(() => true)")
    assert page.eval("view.waiting.length") == 2
    page.eval("input.value='Draft already here'")
    ui.click(page, "#outbox .queued:first-child .link")
    page.wait_for("view.waiting.length === 1 && view.images.length === 1")
    assert page.eval("view.waiting[0].dataset.id") == second_id
    assert page.eval("input.value") == "identical\n\nDraft already here"
    assert page.eval("view.files.map(f => f.path)") == [str(file)]
    assert page.eval("view.images[0].name") == "shot.png"
    assert page.eval("view.images[0].data") == png
    assert not (controller.dir / "images").exists()
    assert controller.state()["queued_messages"][0]["id"] == second_id
    assert len(controller.deferred) == 1


def test_delivery_does_not_remove_identical_deferred_followup_or_resurrect_it(page, queued_session):
    controller = queued_session
    queue_text(page, "same")
    deferred_id = controller.state()["queued_messages"][0]["id"]
    controller.send("same", mode="steer")
    page.wait_for("view.waiting.length === 2")
    controller.agent.take_pending()
    controller.observe("delivered", {"text": "same"})
    page.wait_for("view.waiting.length === 1")
    assert page.eval("view.waiting[0].dataset.id") == deferred_id
    with controller.lock:
        controller.deferred.pop(0)
        controller.forget_waiting("same", "queue")
        controller.emit({"type": "user", "text": "same", "queue_id": deferred_id, "n": 1})
    page.wait_for("view.waiting.length === 0")
    page.eval("setState({...view.state,busy:true})")
    assert page.eval("$('outbox').hidden && view.waiting.length === 0")


def test_late_send_acknowledgement_cannot_recreate_delivered_queue_card(page, queued_session):
    controller = queued_session
    page.eval("window.originalQueueApi=api; api=async (path, body) => { "
              "const result=await originalQueueApi(path, body); "
              "if (path.endsWith('/message')) await new Promise(resolve => window.releaseQueueAck=resolve); "
              "return result; }; input.value='quick follow-up'; void send('queue')")
    try:
        page.wait_for("view.waiting.length === 1 && typeof releaseQueueAck === 'function'")
        entry = controller.state()["queued_messages"][0]
        with controller.lock:
            controller.deferred.pop(0)
            controller.forget_waiting(entry["text"], "queue")
            controller.emit({"type": "user", "text": entry["text"], "queue_id": entry["id"], "n": 1})
        page.wait_for("view.waiting.length === 0")
        page.eval("releaseQueueAck()")
        page.wait_for("!view.sending")
        assert page.eval("$('outbox').hidden && view.waiting.length === 0")
    finally:
        page.eval("api=originalQueueApi")


def test_withdrawal_during_navigation_restores_the_original_conversation_draft(page, queued_session):
    controller = queued_session
    queue_text(page, "Return to the right conversation")
    page.eval("window.originalWithdrawalApi=api; api=async (path, body) => { "
              "const result=await originalWithdrawalApi(path, body); "
              "if (path.endsWith('/unqueue')) await new Promise(resolve => window.releaseWithdrawal=resolve); "
              "return result; }")
    try:
        ui.click(page, "#outbox .link")
        page.wait_for("typeof releaseWithdrawal === 'function'")
        page.eval("api('/api/sessions', {}).then(made => openSession(made.id)).then(() => true)")
        page.eval("input.value='Other conversation draft'; releaseWithdrawal()")
        page.wait_for(f"drafts[{json.dumps(controller.dir.name)}] === 'Return to the right conversation'")
        assert page.eval("input.value") == "Other conversation draft"
        page.eval(f"openSession({json.dumps(controller.dir.name)}).then(() => true)")
        assert page.eval("input.value") == "Return to the right conversation"
        assert page.eval("$('outbox').hidden")
        assert not controller.deferred
    finally:
        page.eval("api=originalWithdrawalApi")
