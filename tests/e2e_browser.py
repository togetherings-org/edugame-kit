"""
Plays the example games in Chromium, the way each platform runs them:

* in the test page as a learning system (SCORM 1.2, like Kolibri Learn and Moodle)
* in the test page as a website (RACHEL, Kiwix: saves in the browser)
* in French, with ?lang=fr, and with the kit's Options panel
* on the Edugame Hub games page (when edugame-hub is installed)
* as a site of pages with a menu (edugame pages with pages.menu), and its standalone copy from a folder

    python -m tests.e2e_browser [--screenshots DIR]

Needs Playwright (pip install playwright; playwright install chromium).
"""
import argparse
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
import threading

from playwright.sync_api import expect, sync_playwright

from edugame import build, cli, kolibri_test, project as projects, screens, testing
from tests.helpers import EXAMPLES, TEMPLATES

NUMBER_HUNT = os.path.join(EXAMPLES, "number-hunt")
MEMORY = os.path.join(EXAMPLES, "memory-match")
SAVED = os.path.join(TEMPLATES, "saved")
LESSONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "lessons")


def serve(folder):
    server = cli.make_preview_server(folder, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


def binary_search(frame):
    """Plays Number Hunt perfectly; returns the number of guesses."""
    low, high = 1, int(frame.locator("#end-high").inner_text())
    for n in range(1, 20):
        guess = (low + high) // 2
        frame.locator("#guess").fill(str(guess))
        frame.locator("#btn-guess").click()
        frame.locator("#history li").nth(n - 1).wait_for(state="attached")
        hint = frame.locator("#history li").nth(n - 1).get_attribute("class")
        if hint == "correct":
            return n
        if hint == "higher":
            low = guess + 1
        else:
            high = guess - 1
    raise AssertionError("Number Hunt didn't end")


def check_never_finishes(page):
    """A game with "completes": false: nothing it does marks it as done, and in Kolibri it stays "not attempted"."""
    work = tempfile.mkdtemp()
    folder = os.path.join(work, "game")
    shutil.copytree(LESSONS, folder)
    path = os.path.join(folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["completes"] = False
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    server, base = serve(folder)
    status = ("s => (JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')"
              "['cmi.core.lesson_status']) === s")
    try:
        frame = test_page(page, base, "scorm")
        page.wait_for_function(status, arg="incomplete", timeout=5000)     # a learning system that isn't Kolibri
        for kolibri in (False, True):
            want = "not attempted" if kolibri else "incomplete"
            if kolibri:
                page.locator("#as-kolibri").check()
                page.locator("#reset").click()
                page.wait_for_function(status, arg=want, timeout=5000)
            frame.locator("#out:has-text('ready')").wait_for()
            assert finish_lesson(frame, "l1", 95, 15)["kept"] == {"acc": 95, "wpm": 15, "plays": 1}   # results are kept as usual
            frame.locator("#all").click()                                   # EduGame.complete() does nothing
            page.wait_for_timeout(500)
            saved = lessons_cmi(page)
            assert saved["cmi.core.lesson_status"] == want and json.loads(saved["cmi.suspend_data"])["l1"] == [95, 15, 1], saved
        page.goto("about:blank")
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_report(page, base):
    """Report a problem: in About and under Download; the details shown are the ones in the link."""
    def shared():
        link = urllib.parse.urlparse(page.locator(".eg-report-go").get_attribute("href"))
        assert (link.netloc, link.path) == ("github.com", "/example/number-hunt/issues/new")
        text = page.locator(".eg-report-text").text_content()
        assert text in urllib.parse.parse_qs(link.query)["body"][0]
        return text
    page.goto(base + "?lang=en")
    page.locator(".eg-get .eg-report-link").wait_for()
    page.evaluate("setTimeout(function () { throw new Error('test fault'); }, 0)")
    page.locator(".eg-about-button").click()
    page.locator(".eg-about .eg-report-link").click()
    expect(page.locator(".eg-overlay")).to_have_count(1)                  # About closed
    page.wait_for_function("/Saved progress: read/.test(document.querySelector('.eg-report-text').textContent)")
    text = shared()
    for part in ("Game: Number Hunt ", "Edugame Kit: ", "Language: en", "Browser: ", "test fault"):
        assert part in text, (part, text)
    page.select_option("#eg-report-where", "kolibri")                     # elsewhere: none of this browser's details
    assert "In Kolibri" in shared() and "Browser: " not in shared()
    page.keyboard.press("Escape")
    expect(page.locator(".eg-report")).to_have_count(0)


def check_screens(browser):
    """The screens page: each screen opens, its choices are in its address, nothing is saved, and --check finds a bad one."""
    work = tempfile.mkdtemp()
    try:
        folder = os.path.join(work, "game")
        shutil.copytree(NUMBER_HUNT, folder)
        cli.main(["pages", folder, "-o", os.path.join(work, "site"), "--repo", "example/number-hunt"])
        server, base = screens.serve(os.path.join(work, "site"))
        context = browser.new_context()
        errors = testing.watch(context)
        page = context.new_page()
        page.goto(base)
        key = "edugame:org.togetherings.number-hunt"
        page.evaluate("k => localStorage.setItem(k, JSON.stringify({ _v: 1, main: [3, 20, 1] }))", key)
        before = page.evaluate("JSON.stringify(Object.entries(localStorage).sort())")
        page.locator(".eg-get a[href='screens/']").click()
        game = page.frame_locator("#game")
        game.locator("html[data-screen=start]").wait_for(state="attached")
        page.locator("#screen button[value=found]").click()
        page.locator("#theme button[value=dark]").click()
        page.select_option("#lang", "fr")
        game.locator("html[data-screen=found][data-theme=dark][lang=fr]").wait_for(state="attached")
        assert "42" in game.locator("#done-summary").inner_text()               # the screen's own "random" number
        expect(page.locator("#screen button[aria-pressed=true]")).to_have_text("Found it")
        game.locator("#btn-again").click()                                      # it can be played, and nothing is kept
        assert page.evaluate("JSON.stringify(Object.entries(localStorage).sort())") == before
        other = context.new_page()
        other.goto(page.url)                                                    # the address opens the same thing
        other.frame_locator("#game").locator("html[data-screen=found][data-theme=dark][lang=fr]").wait_for(state="attached")
        # Every screen in a grid, then the one pressed; light and dark; long words, small buttons, and color blindness
        page.select_option("#view", "every")
        page.wait_for_function("document.querySelectorAll('.cell').length === 8 && !document.getElementById('say').textContent", timeout=60000)
        page.locator(".cell > button", has_text="Playing").click()
        page.frame_locator("#game").locator("html[data-screen=playing]").wait_for(state="attached")
        page.select_option("#view", "themes")
        for n, theme in enumerate(("light", "dark")):
            page.frame_locator("iframe >> nth=%d" % n).locator("html[data-screen=playing][data-theme=%s]" % theme).wait_for(state="attached")
        page.select_option("#view", "one")
        page.select_option("#lang", "en")
        page.locator("#screen button[value=start]").click()
        page.locator("#more").click()
        page.select_option("#words", "long")
        page.locator("#small").check()
        game = page.frame_locator("#game")
        game.locator("html[data-screen=start]").wait_for(state="attached")
        expect(game.locator("#btn-start")).to_have_text("Staaart")
        page.select_option("#sees", "tritanopia")
        assert "tritanopia" in page.evaluate("getComputedStyle(document.getElementById('room')).filter")
        for choice in ("words=long", "small=yes", "sees=tritanopia"):
            assert choice in page.url, page.url
        assert page.evaluate("JSON.stringify(Object.entries(localStorage).sort())") == before
        check_report(page, base)
        assert not [e for e in errors if "test fault" not in str(e)], errors       # (check_report makes that one)
        context.close()
        server.shutdown()
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check_screens_command():
    """edugame screens --check says which screen is too wide, too tall, or stuck. (It starts a browser of its own.)"""
    work = tempfile.mkdtemp()
    try:
        folder = os.path.join(work, "game")
        shutil.copytree(SAVED, folder)
        with open(os.path.join(folder, "tests", "screens.js"), "w", encoding="utf-8") as f:
            f.write("""function style(s) { return function () { document.body.style.cssText = s; }; }
                EduGameScreens.add("wide", { steps: [style("width:3000px")] });
                EduGameScreens.add("tall", { steps: [style("height:3000px")], fits: true });
                EduGameScreens.add("stuck", { steps: [function () { throw new Error("no such thing"); }] });""")
        p = projects.load(folder)
        found = screens.check(p, os.path.join(work, "out"), screens.make(p, os.path.join(work, "out")), say=lambda x: None)
        for want in ("wide-phone-light-en is 2610 pixels too wide", "tall-phone-light-en is ", "stuck-phone-light-en didn't open: no such thing"):
            assert any(x.startswith(want) for x in found), (want, found[:8])
        assert all(x.split("-")[0] in ("wide", "tall", "stuck") for x in found), found
    finally:
        shutil.rmtree(work, ignore_errors=True)


def test_page(page, base, mode, lang=None):
    page.goto(base)
    page.locator("#game").wait_for()
    page.select_option("#mode", mode)
    if lang:
        page.select_option("#lang", lang)
    page.locator("body[data-game=open]").wait_for(state="attached")     # the game the page opened last
    return page.frame_locator("#game")


def cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.togetherings.number-hunt') || '{}')")


def check_scorm(page, base, shots):
    frame = test_page(page, base, "scorm")
    frame.locator("#btn-start").click()
    guesses = binary_search(frame)
    frame.locator("#done:not([hidden])").wait_for()
    assert "That's your best yet." in frame.locator("#done-standing").inner_text()
    assert frame.locator("#btn-exit").is_hidden(), "no way back in a learning system"
    saved = cmi(page)
    record = json.loads(saved["cmi.suspend_data"])
    assert record["_v"] == 1 and record["main"][0] == guesses and record["main"][2] == 1, record
    assert saved["cmi.core.lesson_status"] == "passed", saved  # "passed": Kolibri ignores "completed"
    assert saved["cmi.core.score.raw"] == str(round((20 - guesses) / 19 * 100)), saved  # grade: 1 guess = 100%, 20 = 0%
    assert saved["cmi.core.exit"] == "suspend", saved  # or some systems start afresh next time
    if shots:
        page.screenshot(path=os.path.join(shots, "1-scorm.png"), full_page=True)
    # A save made as the page closes ("leave") reaches the system before LMSFinish ends the session.
    page.evaluate("""() => document.getElementById('game').contentWindow.EduGame.on('leave', function () {
        document.getElementById('game').contentWindow.EduGame.save({ left: 'just now' }); })""")
    # The learning system keeps the save, so the best shows next time.
    page.locator("#reload").click()
    page.frame_locator("#game").locator("#intro-rule:has-text('Your best: %d guesses.')" % guesses).wait_for()
    assert json.loads(cmi(page)["cmi.suspend_data"])["_save"] == {"left": "just now"}, "the leave save arrived" 
    page.locator("#reset").click()
    page.frame_locator("#game").locator("#intro-rule").wait_for()
    assert "Your best" not in page.frame_locator("#game").locator("#intro-rule").inner_text()


def check_french(page, base):
    frame = test_page(page, base, "local", lang="fr")
    frame.locator(".eg-title:has-text('Chasse au nombre')").wait_for()
    assert frame.locator("#btn-start").inner_text() == "Commencer"
    assert frame.locator("html").get_attribute("lang") == "fr"
    assert "Je pense à un nombre de 1 à 100." in frame.locator("#intro-text").inner_text()


def check_local_save(page, base, shots):
    frame = test_page(page, base, "local")
    frame.locator("#question:has-text('What is')").wait_for()
    assert "this browser" in frame.locator("#where").inner_text()
    for level in (2, 3):
        q = frame.locator("#question").inner_text()  # What is a + b?
        a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
        frame.locator("#answers button", has_text=str(a + b)).first.click()
        frame.locator("#level:has-text('Level %d of 5')" % level).wait_for()
    if shots:
        page.screenshot(path=os.path.join(shots, "2-local.png"), full_page=True)
    page.locator("#reload").click()
    page.frame_locator("#game").locator("#level:has-text('Level 3 of 5')").wait_for()
    # Translations: the same game in French.
    page.select_option("#lang", "fr")
    page.frame_locator("#game").locator("#level:has-text('Niveau 3 sur 5')").wait_for()


# A learning system's SCORM connection, put on the test page by hand after the game opened (some systems are slow).
LATE_API = """() => { const store = {}; window.lateStore = store;
  window.API = { LMSInitialize: () => 'true', LMSFinish: () => 'true', LMSCommit: () => 'true',
    LMSGetValue: n => store[n] || '', LMSSetValue: (n, v) => { store[n] = String(v); return 'true'; },
    LMSGetLastError: () => '0', LMSGetErrorString: () => '', LMSGetDiagnostic: () => '' }; }"""


def check_late_scorm(page, base):
    """A shared computer: what another learner left in this browser never reaches a learner whose learning
    system's connection turned up late. Only what this learner played while it was late goes across."""
    key = "edugame:org.example.my-game"
    frame = test_page(page, base, "local")
    frame.locator("#question:has-text('What is')").wait_for()
    page.evaluate("k => localStorage.removeItem(k)", key)
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 1 of 5')").wait_for()
    answer_sum(frame)                                   # the learner before
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    before = page.evaluate("k => localStorage.getItem(k)", key)
    assert before and "_save" in before, before
    # The next learner: the game opens on what this browser kept, then the connection turns up.
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.evaluate(LATE_API)
    page.wait_for_function("() => window.lateStore['cmi.core.lesson_status'] === 'incomplete'", timeout=15000)
    page.wait_for_timeout(500)
    assert "cmi.suspend_data" not in page.evaluate("() => window.lateStore"), "another learner's save was copied"
    # Again, but this learner plays before the connection turns up: their play goes across.
    page.locator("#reload").click()
    frame = page.frame_locator("#game")
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 3 of 5')").wait_for()
    page.wait_for_function("([k, b]) => localStorage.getItem(k) !== b", arg=[key, before])
    mine = json.loads(page.evaluate("k => localStorage.getItem(k)", key))
    page.evaluate(LATE_API)
    page.wait_for_function("() => !!window.lateStore['cmi.suspend_data']", timeout=15000)
    sent = json.loads(page.evaluate("() => window.lateStore['cmi.suspend_data']"))
    assert sent["_save"] == mine["_save"], (sent, mine)
    page.evaluate("() => { delete window.API; }")
    page.evaluate("k => localStorage.removeItem(k)", key)


def answer_sum(frame):
    q = frame.locator("#question").inner_text()  # What is a + b?
    a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
    frame.locator("#answers button", has_text=str(a + b)).first.click()


def saved_cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.my-game') || '{}')")


def check_save_problem(page, base, shots):
    """A save the helper can't read is never written over: the learner chooses."""
    frame = test_page(page, base, "scorm")
    page.locator("#reset").click()
    frame = page.frame_locator("#game")
    frame.locator("#question:has-text('What is')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()

    # Damaged: the helper asks, the game starts afresh, and nothing is saved over it.
    page.locator("#damage").click()
    damaged = saved_cmi(page)["cmi.suspend_data"]
    frame.locator(".eg-problem:has-text('Start over')").wait_for()
    if shots:
        page.screenshot(path=os.path.join(shots, "3-save-problem.png"), full_page=True)
    frame.locator(".eg-problem button:has-text('Play without saving')").click()
    assert frame.locator(".eg-problem").count() == 0
    frame.locator("#level:has-text('Level 1 of 5')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.wait_for_timeout(300)
    assert saved_cmi(page)["cmi.suspend_data"] == damaged, "a damaged save was written over"
    problem = page.frame_locator("#game").locator("html").evaluate(
        "() => EduGame.ready().then(function (i) { return i.saveProblem; })")
    assert problem == "unreadable", problem

    # Start over: saving begins again.
    page.locator("#reload").click()
    frame.locator(".eg-problem button:has-text('Start over')").click()
    frame.locator("#question:has-text('What is')").wait_for()
    answer_sum(frame)
    frame.locator("#level:has-text('Level 2 of 5')").wait_for()
    page.wait_for_timeout(300)
    assert json.loads(saved_cmi(page)["cmi.suspend_data"])["_save"] == {"level": 2}

    # From a newer version of the game: kept, with no way to start over.
    newer = json.dumps({"_v": 99, "_save": {"level": 4}})
    page.evaluate("(t) => API.LMSSetValue('cmi.suspend_data', t)", newer)
    page.locator("#reload").click()
    frame.locator(".eg-problem:has-text('newer version')").wait_for()
    assert frame.locator(".eg-problem button:has-text('Start over')").count() == 0
    frame.locator(".eg-problem button").click()
    answer_sum(frame)
    page.wait_for_timeout(300)
    assert saved_cmi(page)["cmi.suspend_data"] == newer, "a save from a newer version was written over"
    page.locator("#reset").click()


def check_options(browser, base, shots):
    """The kit's Options panel: the theme shows at once, Back puts it back, the language changes on Apply."""
    page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme="light")
    frame = test_page(page, base, "scorm")
    html = frame.locator("html")
    frame.locator(".eg-header .eg-title:has-text('Memory Match')").wait_for()
    assert html.get_attribute("data-theme") == "light"
    frame.locator(".eg-options-button").click()
    card = frame.locator(".eg-card")
    card.wait_for()
    assert card.locator("label[lang=fr]").inner_text().strip() == "Français"
    assert card.locator("legend", has_text="Wrong cards stay face up").count() == 1  # the game's own option
    card.locator("input[name=eg-theme][value=dark]").check()
    assert html.get_attribute("data-theme") == "dark"                     # shown straight away
    card.locator("input[name=eg-text-size][value=largest]").check()
    assert html.evaluate("h => h.style.fontSize") == "137.5%"              # text size: shown straight away too
    page.keyboard.press("Escape")
    assert html.get_attribute("data-theme") == "light" and card.count() == 0  # Back puts it back
    assert html.evaluate("h => h.style.fontSize") == ""
    # About (ⓘ): the game, its version and licence, and no list of other games
    about = frame.locator(".eg-about-button")
    assert about.get_attribute("aria-label") == "About"
    about.click()
    panel = frame.locator(".eg-about .eg-card")
    panel.wait_for()
    assert panel.locator("h2").inner_text() == "About Memory Match"
    assert "Version " in panel.inner_text() and "License: MIT" not in panel.inner_text()
    page.keyboard.press("Tab")                                             # Credits, folded: the keyboard opens it too
    assert frame.locator(":focus").evaluate("e => e.tagName") == "SUMMARY"
    page.keyboard.press("Enter")
    assert "License: MIT" in panel.inner_text() and "Made with Edugame Kit" in panel.inner_text()
    assert panel.locator("h3:has-text('More games')").count() == 0
    assert "faya.games" not in panel.inner_text() and panel.locator("a").count() == 0
    if shots:
        page.screenshot(path=os.path.join(shots, "6-about.png"))
    page.keyboard.press("Escape")
    assert panel.is_hidden() and frame.locator(":focus").get_attribute("class") == "eg-about-button"
    # The header: the icon beside the name, then How to play (?), About and Options
    assert frame.locator(".eg-header .eg-icon").get_attribute("src") == "icon.svg"
    assert [b.get_attribute("aria-label") for b in frame.locator(".eg-header .eg-buttons button").all()] == \
        ["How to play", "About", "Options"]
    frame.locator(".eg-how-button").click()
    how = frame.locator(".eg-how .eg-card")
    how.wait_for()
    assert how.locator("h2").inner_text() == "How to play" and "Turn over two cards" in how.inner_text()
    if shots:
        page.screenshot(path=os.path.join(shots, "6-how-to-play.png"))
    page.keyboard.press("Escape")
    assert frame.locator(".eg-how").count() == 0
    frame.locator("body").press("?")                                       # the ? key opens it too
    how.wait_for()
    page.keyboard.press("Escape")
    # A game's Back button: at the start of the header, running the game's own action
    frame.locator("body").evaluate("() => EduGame.setBack({run: function () { window.backed = true; }})")
    back = frame.locator(".eg-header > .eg-back")
    assert back.inner_text() == "Back" and frame.locator(".eg-header > :first-child").get_attribute("class") == "eg-menu-link eg-back"
    if shots:
        page.screenshot(path=os.path.join(shots, "6-back.png"))
    back.click()
    assert frame.locator("body").evaluate("() => window.backed") is True
    frame.locator("body").evaluate("() => EduGame.setBack(null)")
    assert back.count() == 0
    assert frame.locator(".eg-about").count() == 0, "a closed About leaves the page"
    assert frame.locator("body").evaluate("() => EduGame.keyName('Enter') + '|' + EduGame.keyName('PageUp')") == "Enter|Page Up"
    frame.locator(".eg-options-button").click()
    card.locator("input[name=eg-theme][value=dark]").check()
    card.locator("label[lang=fr]").click()
    assert frame.locator(".eg-title").inner_text() == "Memory Match"      # the language waits for Apply
    if shots:
        page.screenshot(path=os.path.join(shots, "6-options.png"))
    page.keyboard.press("Enter")                                          # Enter on a choice (Français, clicked) applies
    frame.locator(".eg-title:has-text('Paires de cartes')").wait_for()
    frame.locator(".eg-options-button[aria-label='Options']").wait_for()     # (the same word in French)
    assert frame.locator(".eg-options-button").inner_text().strip() == "\u2699"   # a symbol only
    frame.locator("[data-t=again]:has-text('Rejouer')").wait_for(state="attached")
    assert html.get_attribute("lang") == "fr" and html.get_attribute("data-theme") == "dark"
    assert frame.locator("body").evaluate("() => EduGame.keyName('Enter') + '|' + EduGame.keyName(' ')") == "Entrée|Espace"
    assert frame.locator("body").evaluate("() => EduGame.name('English') + '|' + EduGame.name('Kolibri')") == "anglais|Kolibri"
    assert frame.locator(".eg-options-button").get_attribute("title") == "Options"
    assert frame.locator(".eg-about-button").get_attribute("aria-label") == "À propos"
    # The language is kept with the learner's save (here, the learning system's), the theme on this device.
    record = json.loads(page.evaluate(
        "() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.togetherings.memory-match'))['cmi.suspend_data']"))
    assert record["_lang"] == "fr", record
    page.locator("#reload").click()
    page.frame_locator("#game").locator("html[lang=fr][data-theme=dark]").wait_for()
    # On a phone the header still fits.
    page.set_viewport_size({"width": 390, "height": 800})
    assert page.frame_locator("#game").locator("body").evaluate("b => b.scrollWidth <= b.clientWidth + 1")
    page.locator("#reset").click()
    page.frame_locator("#game").locator("html[lang=en][data-theme=light]").wait_for()
    page.close()


def lessons_cmi(page):
    return page.evaluate("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')")


def finish_lesson(frame, board, acc, wpm, passed=True, button=None):
    frame.locator("#board").select_option(board)
    frame.locator("#acc").fill(str(acc))
    frame.locator("#wpm").fill(str(wpm))
    before = frame.locator("#out").inner_text()
    frame.locator(button or ("#passed" if passed else "#failed")).click()
    frame.locator("#out").filter(has_not_text=before).wait_for()  # the result changed
    return json.loads(frame.locator("#out").inner_text())


def check_lessons(page, base):
    """Two scores (both higher is better), a board for each lesson, only passed rounds kept; Kolibri gets no score."""
    frame = test_page(page, base, "scorm")
    frame.locator("#out:has-text('ready')").wait_for()
    assert finish_lesson(frame, "l1", 90, 20)["kept"] == {"acc": 90, "wpm": 20, "plays": 1}
    assert finish_lesson(frame, "l1", 95, 15)["newBest"] is True           # higher accuracy wins, even slower
    assert finish_lesson(frame, "l1", 95, 10)["kept"] == {"acc": 95, "wpm": 15, "plays": 3}  # same accuracy: faster stays
    assert finish_lesson(frame, "l2", 99, 50, passed=False)["kept"] is None  # not passed: not a result
    saved = lessons_cmi(page)
    record = json.loads(saved["cmi.suspend_data"])
    assert record["l1"] == [95, 15, 3] and "l2" not in record, record
    assert saved["cmi.core.lesson_status"] == "passed", saved   # never "completed" (Kolibri ignores it)
    assert saved["cmi.core.score.raw"] == "90", saved            # (95 - 50) / (100 - 50): a learning system's grade
    # In Kolibri, no score is sent: Kolibri would read it as how much is done.
    page.locator("#as-kolibri").check()
    page.locator("#reset").click()            # a new learner, in Kolibri (deleting the save starts the game again)
    # Kolibri answers "" for a status not set yet: opening the game must still mark it "incomplete".
    page.wait_for_function("() => (JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')"
                           "['cmi.core.lesson_status']) === 'incomplete'", timeout=5000)
    frame = page.frame_locator("#game")
    frame.locator("#out:has-text('ready')").wait_for()
    # A round kept with complete: false is a result, but the resource is done only when the game says so.
    assert finish_lesson(frame, "l2", 70, 25, button="#kept")["kept"] == {"acc": 70, "wpm": 25, "plays": 1}
    saved = lessons_cmi(page)
    assert json.loads(saved["cmi.suspend_data"])["l2"] == [70, 25, 1] and saved["cmi.core.lesson_status"] == "incomplete", saved
    frame.locator("#all").click()
    page.wait_for_function("() => JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test'))"
                           "['cmi.core.lesson_status'] === 'passed'", timeout=5000)
    page.locator("#reset").click()
    page.wait_for_function("() => (JSON.parse(localStorage.getItem('edugame-test-scorm:org.example.lessons-test') || '{}')"
                           "['cmi.core.lesson_status']) === 'incomplete'", timeout=5000)
    frame.locator("#out:has-text('ready')").wait_for()
    finish_lesson(frame, "l1", 80, 30)
    saved = lessons_cmi(page)
    assert "cmi.core.score.raw" not in saved and saved["cmi.core.lesson_status"] == "passed", saved
    assert json.loads(saved["cmi.suspend_data"])["l1"] == [80, 30, 1]
    page.locator("#as-kolibri").uncheck()


def _serve_site(site):
    import functools
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=site))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_address[1]


def _stub_counting(page, views=1234):
    """Instead of GoatCounter's script, a stand-in that remembers what it was asked to count; and its counter."""
    page.route("**/gc.zgo.at/count.js", lambda route: route.fulfill(
        content_type="text/javascript",
        body="window.counted = []; window.goatcounter = { count: function (v) { window.counted.push(v); },"
             " get_data: function () { return { p: location.pathname }; } };"))
    page.route("**/example.goatcounter.com/counter/**", lambda route: route.fulfill(
        content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
        body=json.dumps({"count": "{:,}".format(views)})))


def check_pages_counting(browser, shots):
    """A game's website (not full screen): the bare address is the game, with Download and the kit's footer at the
    bottom of its page, and GoatCounter (stubbed here: no network) counts page views and rounds, and shows the views."""
    from edugame import pages

    site = tempfile.mkdtemp(prefix="edugame-site-")
    pages.build_pages(projects.load(NUMBER_HUNT), site, goatcounter="example", repo="togetherings-org/edugame-kit")
    server, base = _serve_site(site)
    try:
        for scheme in ("light", "dark"):
            page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme=scheme)
            _stub_counting(page)
            page.goto(base)
            page.locator(".eg-header .eg-icon").wait_for()
            assert page.locator(".eg-header .eg-icon").get_attribute("src") == "icon.svg"
            page.locator("[data-eg=get] h2:has-text('Download Number Hunt')").wait_for()
            page.locator("[data-eg=footer] [data-eg=views]:has-text('Views for this page: 1,234')").wait_for()
            assert page.locator("[data-eg=views] a").inner_text() == "stats by GoatCounter"
            if shots:
                page.screenshot(path=os.path.join(shots, "5-github-pages-%s.png" % scheme), full_page=True)
            if scheme == "light":
                page.locator("#btn-start").click()
                binary_search(page)
                page.locator("#done:not([hidden])").wait_for()
                page.wait_for_function("window.counted && window.counted.length >= 2")
                paths = page.evaluate("window.counted.map(function (c) { return c.path + (c.event ? ' (event)' : ''); })")
                assert paths == ["/round-started (event)", "/round-finished (event)"], paths
                page.goto(base + "play/?lang=fr")                   # an old link: to the game, in French
                page.wait_for_url(base + "?lang=fr")
                page.locator("html[lang=fr]").wait_for()
                page.locator("[data-eg=footer] [data-eg=views]:has-text('Vues de cette page')").wait_for()
                assert page.locator("[data-eg=views] a").inner_text() == "statistiques par GoatCounter"
            page.close()
        phone = browser.new_page(viewport={"width": 390, "height": 800}, is_mobile=True)
        _stub_counting(phone)
        phone.goto(base)
        phone.locator("[data-eg=views]:has-text('1,234')").wait_for()
        assert phone.evaluate("document.documentElement.scrollWidth") <= 390
        if shots:
            phone.screenshot(path=os.path.join(shots, "5-github-pages-phone.png"), full_page=True)
        phone.close()
    finally:
        server.shutdown()


def check_front_page(browser, shots):
    """A full-screen game (pages.front): its front page has the kit's header with the buttons it names, Play for each
    language, Download and the footer; Options there has only what reaches the game, and the choice does."""
    import shutil

    from edugame import pages

    work = tempfile.mkdtemp(prefix="edugame-front-")
    folder = os.path.join(work, "memory-match")
    shutil.copytree(MEMORY, folder)
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["options"] = dict(data.get("options", {}), header=False)
    data["pages"] = {"front": {"buttons": ["how_to_play", "about", "options"], "options": ["appearance", "text_size"],
                               "keys": [{"keys": [{"keys": ["Enter"], "does": "again"}]}]}}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    site = os.path.join(work, "site")
    pages.build_pages(projects.load(folder), site, goatcounter="example", repo="owner/game")
    server, base = _serve_site(site)
    try:
        for scheme in ("light", "dark"):
            page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme=scheme)
            _stub_counting(page, 42)
            page.goto(base)
            header = page.locator(".eg-header")
            header.locator(".eg-title:has-text('Memory Match')").wait_for()
            assert header.locator(".eg-icon").get_attribute("src") == "play/icon.svg"
            assert [b.get_attribute("aria-label") for b in header.locator(".eg-buttons button").all()] == \
                ["How to play", "About", "Options"]
            page.locator("[data-eg=get] h2:has-text('Download Memory Match')").wait_for()
            page.locator("footer [data-eg=views]:has-text('Views for this page: 42')").wait_for()
            # (#56) Memory Match's blue already passes: white Play text, and the header's buttons edged in the blue
            assert page.evaluate("getComputedStyle(document.querySelector('a.play')).color") == "rgb(255, 255, 255)"
            if shots:
                page.screenshot(path=os.path.join(shots, "8-front-page-%s.png" % scheme), full_page=True)
            page.close()
        page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme="light")
        _stub_counting(page)
        page.goto(base)
        page.locator(".eg-how-button").click()
        panel = page.locator(".eg-how .eg-card")
        panel.wait_for()
        assert "Turn over two cards" in panel.locator(".eg-rules").inner_text()
        assert panel.locator(".eg-keys-heading").inner_text() == "Keyboard" and "Play again" in panel.locator("dl").inner_text()
        if shots:
            page.screenshot(path=os.path.join(shots, "8-front-page-how-to-play.png"))
        page.keyboard.press("Escape")
        page.locator(".eg-options-button").click()
        card = page.locator(".eg-card")
        assert card.locator("legend").all_inner_texts() == ["Appearance", "Text size"]
        card.locator("input[name=eg-theme][value=dark]").check()
        page.locator(".eg-actions .eg-primary").click()
        page.locator("a.play").click()                          # the choice reaches the game
        page.wait_for_url(base + "play/")
        page.locator("html[data-theme=dark]").wait_for()
        assert page.locator(".eg-header").count() == 0          # the game itself stays full screen
        page.close()
        phone = browser.new_page(viewport={"width": 390, "height": 800}, is_mobile=True)
        _stub_counting(phone)
        phone.goto(base)
        phone.locator(".eg-header .eg-title").wait_for()
        assert phone.evaluate("document.documentElement.scrollWidth") <= 390
        if shots:
            phone.screenshot(path=os.path.join(shots, "8-front-page-phone.png"), full_page=True)
        phone.close()
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)
    check_light_accent(browser, shots)


def colour_of(page, sel, want="rgb(17, 17, 17)", wait=3000):
    """The text colour of sel, once it's `want` (or after `wait` ms)."""
    try:
        page.wait_for_function("([s, w]) => { const e = document.querySelector(s); return e && getComputedStyle(e).color === w; }",
                               arg=[sel, want], timeout=wait)
    except Exception:
        pass
    return page.evaluate("s => getComputedStyle(document.querySelector(s)).color", sel)


def colours(page, sel):
    """What a failed colour check saw: the element's colour, background and class, and the kit's accent variables."""
    return page.evaluate("s => { const e = document.querySelector(s), r = getComputedStyle(document.documentElement); "
                         "return [getComputedStyle(e).color, getComputedStyle(e).backgroundColor, e.className, "
                         "r.getPropertyValue('--eg-on-accent'), r.getPropertyValue('--eg-accent'), "
                         "document.documentElement.getAttribute('style')]; }", sel)


def check_light_accent(browser, shots):
    """(#56) A light accent (Bobo na Mi's pink, #ff7eb6): near-black text on it (white would be 2.4:1), on the front
    page's Play and the panels' main button, and the front page's header buttons edged in the text's colour (the pink
    is 2.2:1 on the light page). A game's own --eg-accent in a theme is followed when the theme changes."""
    import shutil

    from edugame import pages

    work = tempfile.mkdtemp(prefix="edugame-accent-")
    folder = os.path.join(work, "memory-match")
    shutil.copytree(MEMORY, folder)
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["color"] = "#ff7eb6"
    data["pages"] = {"front": {"buttons": ["about", "options"]}}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    site = os.path.join(work, "site")
    pages.build_pages(projects.load(folder), site, repo="owner/game")
    server, base = _serve_site(site)
    css = "(sel, prop) => getComputedStyle(document.querySelector(sel))[prop]"
    try:
        for scheme in ("light", "dark"):
            page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme=scheme)
            page.goto(base)
            page.locator(".eg-header .eg-options-button").wait_for()
            page.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--eg-on-accent')")
            assert colour_of(page, "a.play") == "rgb(17, 17, 17)", (scheme, colours(page, "a.play"))
            edge = page.evaluate(css, [".eg-options-button", "borderTopColor"])
            text = page.evaluate(css, [".eg-options-button", "color"])
            assert edge == text, (scheme, edge, text)          # the text's colour, not the faint pink
            page.locator(".eg-options-button").click()
            page.locator(".eg-actions .eg-primary").wait_for()
            assert colour_of(page, ".eg-actions .eg-primary") == "rgb(17, 17, 17)", \
                (scheme, colours(page, ".eg-actions .eg-primary"))
            if shots:
                page.screenshot(path=os.path.join(shots, "8-light-accent-%s.png" % scheme))
            page.close()
        # In the game: a game that sets its own, darker --eg-accent for a theme gets white text on it again
        page = browser.new_page(viewport={"width": 1000, "height": 760}, color_scheme="light")
        page.goto(base + "play/")
        page.wait_for_function("window.EduGame && getComputedStyle(document.documentElement).getPropertyValue('--eg-on-accent')")
        on = "() => getComputedStyle(document.documentElement).getPropertyValue('--eg-on-accent').trim()"
        assert page.evaluate(on) == "#111"
        page.evaluate("() => { const s = document.createElement('style'); "
                      "s.textContent = ':root[data-theme=dark] { --eg-accent: #c2347a; }'; document.head.appendChild(s); "
                      "EduGame.setTheme('dark', false); }")
        assert page.evaluate(on) == "#fff"
        page.evaluate("() => EduGame.setTheme('light', false)")
        assert page.evaluate(on) == "#111"
        page.close()
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_site(browser, shots):
    """A game with packages and a menu: each page at its own address, Options going to the other language's page,
    the header's link back to the menu, and the standalone copy opened from a folder (file://)."""
    import functools
    import shutil
    import zipfile
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import pages
    from tests.test_site import with_menu

    work = tempfile.mkdtemp(prefix="edugame-site-")
    p = projects.load(with_menu(__import__("pathlib").Path(work)))
    pages.build_pages(p, os.path.join(work, "root", "game"))

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/game/" % server.server_address[1]
    errors = []
    try:
        context = browser.new_context(locale="fr-FR", viewport={"width": 900, "height": 700})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base)                                         # the visitor's language: French
        page.wait_for_url("**/game/fr/")
        page.locator("a.pkg").first.wait_for()
        assert page.locator("a.pkg").all_inner_texts() == ["Leçon un", "Leçon deux"]
        assert page.locator(".eg-menu-link").count() == 0      # no link to the menu on the menu
        page.locator("a.pkg").nth(1).click()
        page.wait_for_url("**/game/fr/lesson-02/")
        assert page.title() == "Leçon deux"
        # About is about the whole game, not the package: "À propos de <the game>"
        page.locator(".eg-about-button").click()
        title = page.locator(".eg-about .eg-card h2").inner_text()
        assert title == "À propos de " + page.evaluate("EduGame.t('title')") and "Leçon deux" not in title, title
        page.keyboard.press("Escape")
        page.locator(".eg-options-button").click()             # English has no lesson 2: its menu
        page.locator("input[name=eg-language][value=en]").check()
        page.locator(".eg-actions .eg-primary").click()
        page.wait_for_url("**/game/en/")
        page.locator("a.pkg").first.click()
        page.wait_for_url("**/game/en/lesson-01/")
        if shots:
            page.screenshot(path=os.path.join(shots, "6-site-page.png"))
        page.locator(".eg-options-button").click()             # French has lesson 1: the same lesson
        page.locator("input[name=eg-language][value=fr]").check()
        page.locator(".eg-actions .eg-primary").click()
        page.wait_for_url("**/game/fr/lesson-01/")
        page.evaluate("EduGame.setBack({run: function () {}})")    # a game's Back takes the menu link's place
        assert page.locator(".eg-menu-link:visible").count() == 1 and page.locator(".eg-back").is_visible()
        page.evaluate("EduGame.setBack(null)")
        page.locator(".eg-menu-link").click()
        page.wait_for_url("**/game/fr/")
        page.goto(base + "play/lesson-01/?lang=en")            # an old address, with an old link's language
        page.wait_for_url("**/game/en/lesson-01/")
        page.goto(base)                                        # the last choice in Options comes first
        page.wait_for_url("**/game/fr/")
        context.close()

        # The standalone copy, from a folder: one page, every page at a #address.
        folder = os.path.join(work, "standalone")
        zipfile.ZipFile(pages.standalone_zip(p, work)).extractall(folder)
        context = browser.new_context(locale="en-US")
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("file://" + os.path.join(folder, "index.html"))
        page.locator("a.pkg").first.wait_for()
        assert page.url.endswith("#en"), page.url
        page.locator("a.pkg").first.click()
        expect(page).to_have_url(re.compile("#en/lesson-01$"))
        expect(page).to_have_title("Lesson one")
        page.locator(".eg-menu-link").wait_for()
        page.locator(".eg-options-button").click()
        page.locator("input[name=eg-language][value=fr]").check()
        page.locator(".eg-actions .eg-primary").click()
        expect(page).to_have_url(re.compile("#fr/lesson-01$"))     # the page loads again, in French
        expect(page).to_have_title("Leçon un")
        page.locator("html[lang=fr] .eg-menu-link").wait_for()
        page.locator(".eg-menu-link").click()
        page.locator("a.pkg >> nth=1").wait_for()
        context.close()
        assert not errors, errors
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_menu_order(browser):
    """The starter menu's headings in pages.menu.headings' order (not edugame.json's), a package's short name
    ("name"), and a picture that can't load left out (0.6.2)."""
    import functools
    import shutil
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import cli, pages
    from tests.test_languages import packaged

    work = tempfile.mkdtemp(prefix="edugame-order-")
    folder = packaged(__import__("pathlib").Path(work))
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["packages"][0]["config"]["menu"] = {"heading": "menu.later"}
    data["packages"][1].setdefault("config", {})["menu"] = {"heading": "menu.sooner", "name": "menu.short",
                                                             "picture": "missing.svg"}
    data.setdefault("pages", {})["menu"] = {"page": "menu.html", "files": ["menu/*"],
                                            "headings": ["menu.sooner", "menu.later"]}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    for code, words in (("en", {"menu.sooner": "Sooner", "menu.later": "Later", "menu.short": "Two"}),
                        ("fr", {"menu.sooner": "Avant", "menu.later": "Après", "menu.short": "Deux"})):
        path = os.path.join(folder, "lang", code + ".json")
        with open(path, encoding="utf-8") as f:
            all_words = json.load(f)
        all_words.update(words)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(all_words, f, ensure_ascii=False, indent=2)
    cli.main(["menu", folder])
    pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"))

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        context = browser.new_context(locale="fr-FR")
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("http://127.0.0.1:%d/game/fr/" % server.server_address[1])
        page.locator(".eg-menu-item").first.wait_for()
        heads = page.eval_on_selector_all(".eg-menu-heading", "hs => hs.map(h => h.textContent)")
        assert heads == ["Avant", "Après"], heads                       # pages.menu.headings' order
        names = page.eval_on_selector_all(".eg-menu-name", "ns => ns.map(n => n.firstChild.textContent.trim())")
        assert names == ["Deux", "Leçon un"], names                     # the short name; then lesson 1
        page.wait_for_function("document.querySelector('.eg-menu-picture img').style.display === 'none'")
        assert page.eval_on_selector_all(".eg-menu-item", "bs => bs.map(b => b.getAttribute('data-number'))") == [None, "1"]
        assert "next" in page.locator(".eg-menu-item").nth(1).get_attribute("class")
        assert not errors, errors
        context.close()
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_menu_sections(browser, shots):
    """"numbers": "heading": each heading in a card a section, numbered from 1 with its own "x of y done" (and no
    total for the card), the number keys in the section you're in; and an optional lesson after a section's review:
    "Optional", numbered on, not counted, never "Next"."""
    import functools
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import cli, pages
    from tests.test_languages import packaged

    work = tempfile.mkdtemp(prefix="edugame-sections-")
    folder = packaged(__import__("pathlib").Path(work))
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    one, two = data["packages"]
    one.setdefault("config", {})["menu"] = {"heading": "menu.a"}
    two.setdefault("config", {}).update(lesson="02", menu={"heading": "menu.b"})
    data["packages"] = [one,
                        {"id": "review-a", "title": "package.review", "files": ["lessons/01/*"],
                         "config": {"lesson": "01", "menu": {"review": True, "heading": "menu.a"}}},
                        {"id": "extra-a", "title": "package.extra", "files": ["lessons/01/*"],
                         "config": {"lesson": "01", "menu": {"optional": True, "heading": "menu.a"}}},
                        two]
    data.setdefault("pages", {})["menu"] = {"page": "menu.html", "files": ["menu/*"], "numbers": "heading"}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    for code in ("en", "fr"):
        path = os.path.join(folder, "lang", code + ".json")
        with open(path, encoding="utf-8") as f:
            words = json.load(f)
        words.update({"menu.a": "Clé de sol", "menu.b": "Clé de fa", "package.review": "Révision",
                      "package.extra": "Encore plus"})
        with open(path, "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False, indent=2)
    cli.main(["menu", folder])
    pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"), repo="owner/game")

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/game/" % server.server_address[1]
    errors = []
    try:
        context = browser.new_context(locale="fr-FR", viewport={"width": 900, "height": 900})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(base)
        page.wait_for_url("**/game/fr/")
        items = page.locator(".eg-menu-item")
        items.first.wait_for()
        marks = page.eval_on_selector_all(".eg-menu-mark", "ms => ms.map(m => m.textContent)")
        assert marks == ["1", "★", "2", "1"], marks                # each section from 1; the optional one numbered on
        heads = page.eval_on_selector_all(".eg-menu-heading", "hs => hs.map(h => h.textContent)")
        assert heads == ["Clé de sol 0 sur 1 terminées", "Clé de fa 0 sur 1 terminées"], heads   # its own count
        assert page.locator("#egMenuDone").is_hidden(), "no total for a card of sections"
        assert items.nth(2).locator(".eg-menu-optional").inner_text() == "Facultative"
        assert "next" in items.first.get_attribute("class")
        if shots:
            page.screenshot(path=os.path.join(shots, "menu-sections.png"), full_page=True)
        # The number keys: in the section you're in
        items.nth(3).focus()
        page.keyboard.press("Digit1")
        page.wait_for_url("**/game/fr/lesson-02/")
        # The first section done, review and all: "Next" goes on to the second section, never the optional lesson
        for pkg in ("lesson-01", "review-a"):
            page.goto(base + "fr/%s/" % pkg)
            page.wait_for_function("window.EduGame && EduGame.site()")
            page.evaluate("EduGame.complete()")
            page.wait_for_timeout(300)
        page.goto(base + "fr/")
        items.first.wait_for()
        page.locator(".eg-menu-item.done >> nth=1").wait_for()
        heads = page.eval_on_selector_all(".eg-menu-heading", "hs => hs.map(h => h.textContent)")
        assert heads[0] == "Clé de sol 1 sur 1 terminées", heads
        assert "next" not in items.nth(2).get_attribute("class") and "next" in items.nth(3).get_attribute("class")
        context.close()
    finally:
        server.shutdown()
    assert not errors, errors


def check_starter_menu(browser, shots):
    """edugame menu's starter menu on a site: the packages as buttons, "Download {game}" with the release link,
    a package marked done once its page calls EduGame.complete(), and a review (the whole row, ★, not counted) with
    each card numbered from 1."""
    import functools
    import shutil
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    from edugame import cli, pages, testing
    from tests.test_languages import packaged

    work = tempfile.mkdtemp(prefix="edugame-starter-")
    folder = packaged(__import__("pathlib").Path(work))
    # The second package in a card of its own: a group with any name, titled by menu.<group>_heading
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["packages"][1].setdefault("config", {})["menu"] = {"group": "more"}
    # A review after the first lesson, in the first card; each card numbered from 1
    data["packages"].append({"id": "review", "title": "package.review", "files": ["lessons/01/*"],
                             "config": {"lesson": "01", "menu": {"review": True}}})
    data.setdefault("pages", {})["menu"] = {"page": "menu.html", "files": ["menu/*"], "numbers": "card"}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    for code, title in (("en", "More lessons"), ("fr", "D'autres leçons")):
        path = os.path.join(folder, "lang", code + ".json")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                words = json.load(f)
            words["menu.more_heading"] = title
            words["package.review"] = "Review" if code == "en" else "Révision"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(words, f, ensure_ascii=False, indent=2)
    cli.main(["menu", folder])
    pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"), repo="owner/game")

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):                  # the site is built again below: never the old files from the cache
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=os.path.join(work, "root")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/game/" % server.server_address[1]
    errors = []
    try:
        context = browser.new_context(locale="fr-FR", viewport={"width": 900, "height": 900})
        page = context.new_page()
        page.on("pageerror", lambda e: errors.append(str(e)))
        warnings = []
        page.on("console", lambda m: m.type in ("warning", "error") and warnings.append(m.text))
        page.goto(base)
        page.wait_for_url("**/game/fr/")
        items = page.locator(".eg-menu-item")
        items.first.wait_for()
        assert items.count() == 3 and "next" in items.first.get_attribute("class")
        assert page.locator("#egMenuDone").inner_text() == "0 sur 1 terminées"         # the review isn't counted
        marks = page.eval_on_selector_all(".eg-menu-mark", "ms => ms.map(m => m.textContent)")
        assert marks == ["1", "★", "1"], marks                     # lesson 1, the review; the second card's lesson 1
        review = page.locator("li[data-review]")
        assert review.get_attribute("class") == "wide"
        first, rev = items.first.bounding_box(), review.bounding_box()
        assert rev["y"] > first["y"] + first["height"] - 1, "a row of its own, below the lesson, even beside a gap"
        assert rev["width"] > first["width"] * 1.8, "the whole row"
        assert page.locator(".eg-menu-card h2").nth(1).inner_text() == "D'autres leçons"
        # The text starts at the top of its button; the circle sits in the middle
        box = items.first.bounding_box()
        mark = items.first.locator(".eg-menu-mark").bounding_box()
        text = items.first.locator(".eg-menu-text").bounding_box()
        assert abs((mark["y"] + mark["height"] / 2) - (box["y"] + box["height"] / 2)) < 2
        assert text["y"] - box["y"] < 14
        get = page.locator("[data-eg=get]")
        assert get.locator("h2").inner_text().startswith("Télécharger ")
        assert get.locator("a").first.get_attribute("href") == "https://github.com/owner/game/releases/latest"
        assert "my-game-standalone-0.1.0.zip" in get.inner_text() and "sans Kolibri" in get.inner_text()
        assert get.locator("li").count() == 2, "Kolibri and Moodle: each package's zip"
        rachel = get.locator("p", has=page.locator("b", has_text="RACHEL"))
        assert "my-game-standalone-0.1.0.zip" in rachel.inner_text() and "**" not in get.inner_text()
        items.first.click()
        page.wait_for_url("**/game/fr/lesson-01/")
        page.wait_for_function("window.EduGame && EduGame.site()")
        page.evaluate("EduGame.complete()")
        page.wait_for_timeout(300)
        page.goto(base + "fr/")
        page.locator(".eg-menu-item.done").wait_for()
        assert page.locator("#egMenuDone").inner_text() == "1 sur 1 terminées"
        assert "next" not in items.nth(1).get_attribute("class")    # the review comes after lesson 2 in edugame.json
        assert "next" in items.nth(2).get_attribute("class")
        numbers = page.eval_on_selector_all(".eg-menu-item", "bs => bs.map(b => b.getAttribute('data-number'))")
        assert numbers == ["1", None, "1"], numbers                     # each card's own number keys
        if shots:
            page.screenshot(path=os.path.join(shots, "7-starter-menu.png"), full_page=True)
        # Keys (EduGame.arrowNav): from nowhere an arrow goes to "Next"; Home and End; 1 in the card you're in
        focused = lambda: page.evaluate("document.activeElement.className")
        page.keyboard.press("ArrowDown")
        assert "next" in focused(), focused()
        page.keyboard.press("Home")
        assert "done" in focused(), focused()
        page.keyboard.press("End")
        assert "next" in focused(), focused()
        # EduGame.say and EduGame.dialog
        page.evaluate("EduGame.say('Bonjour')")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=polite]').textContent === 'Bonjour'")
        # EduGame.prompt: the line waiting goes first, in one breath; urgent drops polite lines and interrupts; the
        # prompt describes the control the keys go to
        page.evaluate("""() => {
            window.q = document.createElement('p'); q.textContent = 'Trouve le  Ghana'; document.body.appendChild(q);
            window.box = document.createElement('input'); box.setAttribute('aria-describedby', 'other'); document.body.appendChild(box);
            EduGame.say('Juste.');
            EduGame.prompt(q, { controls: box, urgent: true });
        }""")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=assertive]').textContent === 'Juste. Trouve le Ghana'")
        page.wait_for_timeout(100)
        assert page.evaluate("document.querySelector('.eg-say[aria-live=polite]').textContent") == ""
        assert page.evaluate("box.getAttribute('aria-describedby')") == "other " + page.evaluate("q.id")
        page.evaluate("EduGame.say('Faux.'); EduGame.prompt(null, { text: 'Encore' })")
        page.wait_for_function("document.querySelector('.eg-say[aria-live=polite]').textContent === 'Faux. Encore'")
        page.evaluate("q.remove(); box.remove()")
        # EduGame.arrowNav: 0 presses the button numbered 10
        page.evaluate("""() => {
            const box = document.createElement('div'); box.id = 'ten'; document.body.appendChild(box);
            box.innerHTML = '<button data-number="9">9</button><button data-number="10">10</button>';
            box.lastChild.onclick = () => { window.ten = true; };
            EduGame.arrowNav(box, 'button', { numbers: true });
        }""")
        page.keyboard.press("Numpad0")
        assert page.evaluate("window.ten") is True
        page.evaluate("document.getElementById('ten').remove()")
        page.evaluate("""() => {
            const back = document.createElement('div'); back.id = 'dlg'; back.hidden = true;
            back.innerHTML = '<div id="dlgCard"><button id="a">A</button><button id="b">B</button></div>';
            document.body.appendChild(back);
            window.dlg = EduGame.dialog(back, { card: document.getElementById('dlgCard'), close: document.getElementById('b') });
        }""")
        page.evaluate("dlg.open()")
        assert page.evaluate("document.activeElement.id") == "a"
        assert page.get_attribute("#dlgCard", "role") == "dialog"
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") == "a"                 # Tab stays inside
        page.keyboard.press("ArrowRight")                                       # arrowNav leaves a dialog alone
        assert page.evaluate("document.activeElement.id") == "a"
        page.keyboard.press("Escape")
        assert page.evaluate("dlg.isOpen()") is False and page.evaluate("document.getElementById('dlg').hidden")
        assert "next" in focused(), focused()                                   # the keyboard goes back
        # EduGame.addKeys: How to play (?) beside About and Options, with the keys (? and /), keys the kit runs, the hint
        page.evaluate("""() => {
            window.ran = 0;
            EduGame.addKeys({ id: 'menu', title: 'kit.menu', hint: 'kit.menu_next', keys: [
                { keys: ['Tab'], label: 'kit.menu', does: 'kit.menu_heading' },
                { keys: ['x', 'X'], label: 'kit.apply', does: 'kit.back', run: () => { window.ran++; } },
                { keys: ['0'], label: 'kit.language', does: 'kit.appearance', run: () => { window.ran += 10; } },
                { help: true },
                { keys: ['q'], label: 'kit.theme_dark', does: 'kit.theme_light', when: () => false } ] });
            EduGame.addKeys({ id: 'other', title: 'kit.options', when: () => window.otherOn, keys: [
                { keys: ['k'], label: 'kit.theme_auto', does: 'kit.theme_auto_hint' } ] });
        }""")
        assert page.locator(".eg-header .eg-buttons .eg-keys-button + .eg-about-button + .eg-options-button").count() == 1
        assert page.get_attribute(".eg-keys-button", "aria-label") == "Comment jouer"
        rows = testing.check_keys_list(page)
        assert rows == [("Menu", None), ("← / → / ↑ / ↓", "Aller à la leçon la plus proche dans ce sens"),     # the menu's
                        ("Début / Fin", "La première ou la dernière leçon"),                                 # own keys
                        ("1", "Ouvrir la leçon qui porte ce numéro, dans ce groupe"),
                        ("Menu", None), ("Menu", "Leçons"), ("Appliquer", "Retour"), ("Langue", "Apparence"),
                        ("? /", "Ce panneau")], rows
        page.evaluate("window.otherOn = true")
        rows = testing.check_keys_list(page, keys=("?",))
        assert rows[0] == ("Menu", None) and rows[-2:] == [("Options", None), ("Auto", "(suit le réglage clair ou sombre de cet appareil)")], rows
        page.keyboard.press("X")
        page.keyboard.press("Digit0")                                           # the 0 key by its place (AZERTY: à)
        assert page.evaluate("window.ran") == 11
        assert page.locator(".eg-key-hint").inner_text() == "Suivante"         # the first key showed the hint
        testing.check_panel(page, lambda: page.click(".eg-keys-button"), ".eg-keys", opener=".eg-keys-button")
        # Closed panels leave the page, and EduGame.panelOpen says whether one shows (or an event came from one)
        page.evaluate("EduGame.openKeys()")
        assert page.evaluate("EduGame.panelOpen()") is True
        page.evaluate("EduGame.closeKeys()")
        assert page.evaluate("document.querySelectorAll('.eg-overlay').length") == 0          # (the test's own dialog stays, hidden)
        assert page.evaluate("EduGame.panelOpen()") is False
        assert page.evaluate("""() => {
            const d = document.createElement('div'); d.setAttribute('role', 'dialog');
            const b = document.createElement('button'); d.appendChild(b); document.body.appendChild(d);
            let inside = null, outside = null;
            const look = e => { if (e.target === b) inside = EduGame.panelOpen(e); else outside = EduGame.panelOpen(e); };
            document.addEventListener('click', look);
            b.click(); document.body.click();
            document.removeEventListener('click', look); d.remove();
            return [inside, outside];
        }""") == [True, False]
        # A key in two parts at once: a warning (which testing.watch fails on), and EduGame.keyConflicts lists it
        assert not testing.key_conflicts(page) and not warnings, warnings
        page.evaluate("EduGame.addKeys({ id: 'clash', keys: [{ keys: ['1'], label: 'kit.menu', does: 'kit.back', run: () => {} },"
                      " { keys: ['/'], label: 'kit.menu', does: 'kit.back' }, { keys: ['Home'], label: 'kit.menu' }] })")
        clashes = testing.key_conflicts(page)
        assert {"key": "1", "parts": ["eg-menu", "clash"]} in clashes and {"key": "/", "parts": ["kit", "clash"]} in clashes, clashes
        assert not [c for c in clashes if c["key"] == "Home"], clashes        # neither runs it: the game routes it
        assert any('"1" is in "eg-menu" and "clash"' in w for w in warnings), warnings
        warnings.clear()
        page.keyboard.press("Digit1")             # numbers per card: the focus isn't in the menu, so the card with Next
        page.wait_for_url("**/game/fr/lesson-02/")
        page.wait_for_function("window.EduGame && EduGame.site()")
        page.evaluate("EduGame.complete()")
        page.wait_for_timeout(300)
        page.goto(base + "fr/")
        page.locator(".eg-menu-item.done >> nth=1").wait_for()
        assert "next" in items.nth(1).get_attribute("class")    # the review: the first not done after the last done
        items.nth(2).focus()                                    # in the second card, 1 is its lesson, not the first card's
        page.keyboard.press("Digit1")
        page.wait_for_url("**/game/fr/lesson-02/")
        # "number_keys": false: no number keys
        with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
            data = json.load(f)
        # and "mark_keys": true: the review's own mark R is its key, in either case
        data["pages"]["menu"].update(number_keys=False, mark_keys=True)
        data["packages"][2]["config"]["menu"]["mark"] = "R"
        with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        pages.build_pages(projects.load(folder), os.path.join(work, "root", "game"), repo="owner/game")
        page.goto(base + "fr/")
        items.first.wait_for()
        page.keyboard.press("Digit1")
        page.wait_for_timeout(500)
        assert page.url.endswith("/game/fr/"), page.url
        marks = page.eval_on_selector_all(".eg-menu-mark", "ms => ms.map(m => m.textContent)")
        assert marks == ["✓", "R", "✓"], marks
        rows = testing.check_keys_list(page)
        assert ("R", "Ouvrir la leçon qui porte cette lettre ou ce signe") in rows and not [r for r in rows if r[0] == "1"], rows
        page.keyboard.press("r")
        page.wait_for_url("**/game/fr/review/")
        context.close()
        assert not errors, errors
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)


def check_edugame_hub(browser, shots):
    """The same games on the Edugame Hub games page, through the plugin's SDK."""
    try:
        from edugame_hub import devserver, registry
    except ImportError:
        print("skip Edugame Hub games page (edugame-hub isn't installed)")
        return
    from http.server import ThreadingHTTPServer

    games = tempfile.mkdtemp(prefix="edugame-kg-")
    for folder in (NUMBER_HUNT, SAVED, LESSONS):
        p = projects.load(folder)
        build.build_folder(p, os.path.join(games, p.slug))
    os.environ["KOLIBRI_HOME"] = tempfile.mkdtemp(prefix="edugame-kolibri-")
    os.environ["EDUGAME_HUB_PATH"] = games
    os.environ["EDUGAME_HUB_DEV_QUIET"] = "1"
    registry.discover(refresh=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), devserver.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    try:
        page = browser.new_page(viewport={"width": 1100, "height": 860})
        page.goto(base + "?as=amina#/play/g-org.togetherings.number-hunt")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#intro-rule:has-text('Your first attempt is the one that counts')").wait_for()
        # The games page shows the title already: the kit's header has only the Options button.
        frame.locator(".eg-header.eg-no-title .eg-options-button").wait_for()
        assert frame.locator(".eg-title").is_hidden()
        frame.locator("#btn-start").click()
        guesses = binary_search(frame)
        frame.locator("#done-standing:has-text('number 1 of 1')").wait_for()
        assert frame.locator("#board tbody tr").count() == 1
        assert frame.locator("#btn-exit").is_visible()
        if shots:
            page.screenshot(path=os.path.join(shots, "3-edugame-hub.png"), full_page=True)
        page.goto(base + "?as=amina#/board/g-org.togetherings.number-hunt")
        page.locator(".scores, table").first.wait_for()
        assert str(guesses) in page.locator("body").inner_text()
        # A Saved Game keeps its save in the learner's account.
        page.goto(base + "?as=amina#/play/g-org.example.my-game")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#where:has-text('your account')").wait_for()
        q = frame.locator("#question").inner_text()
        a, b = [int(x) for x in q.replace("What is ", "").rstrip("?").split(" + ")]
        # Wait until the plugin has the save before leaving the page (on a slow machine it can still be on its way).
        with page.expect_response(lambda r: r.url.endswith("/state") and r.request.method == "POST"):
            frame.locator("#answers button", has_text=str(a + b)).first.click()
        frame.locator("#level:has-text('Level 2 of 5')").wait_for()
        page.goto(base + "?as=ben#/")
        page.goto(base + "?as=amina#/play/g-org.example.my-game")
        page.frame_locator("iframe.game-frame").locator("#level:has-text('Level 2 of 5')").wait_for()
        # Two scores and lessons: the plugin ranks them and has a board for each lesson, and a total.
        page.goto(base + "?as=amina#/play/g-org.example.lessons-test")
        frame = page.frame_locator("iframe.game-frame")
        frame.locator("#out:has-text('edugame-hub')").wait_for()
        finish_lesson(frame, "l1", 90, 20)
        finish_lesson(frame, "l2", 95, 30)
        finish_lesson(frame, "l2", 99, 50, passed=False)  # not passed: no result
        page.goto(base + "?as=amina#/board/g-org.example.lessons-test/b/l2")
        page.locator(".panel.board tbody tr").first.wait_for()
        row = page.locator(".panel.board tbody tr").first.inner_text()
        assert "95%" in row and "30 wpm" in row, row
        assert page.locator(".board-link").all_inner_texts() == ["All lessons", "Lesson 1", "Lesson 2"]
        page.locator(".board-link", has_text="All lessons").click()
        page.locator(".panel.board h2:has-text('All lessons')").wait_for()
        total = page.locator(".panel.board tbody tr").first.inner_text()
        assert "92.5%" in total and "Amina" in total, total  # (90 + 95) / 2
        if shots:
            page.screenshot(path=os.path.join(shots, "4-edugame-hub-lessons.png"), full_page=True)
        page.close()
    finally:
        server.shutdown()


def check_play_steps(browser, folder, shots):
    """The play steps edugame kolibri-test uses (tests/kolibri_play.py) work, here in the
    test page as a learning system, so they're right before a real Kolibri runs them."""
    steps = kolibri_test.load_play(os.path.join(folder, kolibri_test.PLAY_FILE))
    server, base = serve(folder)
    page = browser.new_page(viewport={"width": 1200, "height": 860})
    report = kolibri_test.Report()
    game = kolibri_test.Game(page, report, shots, {})
    game.where = "test-page"
    try:
        test_page(page, base, "scorm")
        for visit, step in ((1, steps.first_visit), (2, steps.came_back)):
            if visit == 2:
                page.locator("#reload").click()
                page.wait_for_timeout(500)
            game.visit = visit
            game.frame = kolibri_test.find_game(page, timeout=20)
            assert game.frame is not None and game.frame != page.main_frame
            assert kolibri_test.helper_state(game.frame)["platform"] == "scorm"
            step(game)
        assert not report.failures, "%s: %s" % (folder, report.failures)
        assert game.expect_complete
    finally:
        page.close()
        server.shutdown()


def check_look(browser, shots):
    """Quick Sums in both styles: on the plainer one, no EduGame.look and nothing of it; on the bold one, the game's row in
    the header where there's room, the chick's faces, the eggs, the badge, and the results, with no words in the pictures."""
    import shutil

    work = tempfile.mkdtemp(prefix="edugame-look-")
    example = os.path.join(os.path.dirname(NUMBER_HUNT), "quick-sums")
    errors = []
    try:
        for style in ("plain", "bold"):
            folder = os.path.join(work, style)
            shutil.copytree(example, folder)
            path = os.path.join(folder, "edugame.json")
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            data["look"]["style"] = style
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            check_play_steps(browser, folder, None)
            server, base = serve(folder)
            page = browser.new_page(viewport={"width": 1366, "height": 768}, color_scheme="light", reduced_motion="reduce")
            page.on("pageerror", lambda e: errors.append("%s: %s" % (style, e)))
            try:
                page.goto(base + "game/")
                page.locator("button.level").first.wait_for()
                bold = style == "bold"
                look = lambda js: page.evaluate("() => { const row = document.getElementById('row'); return %s; }" % js)
                shot = lambda name: shots and page.screenshot(path=os.path.join(shots, "look-%s-%s.png" % (style, name)))

                def answer(ok=True):
                    a, b = page.locator("#sum").inner_text().replace("=", "").split("+")
                    page.locator("#answer").fill(str(int(a) + int(b) + (0 if ok else 1)))
                    page.keyboard.press("Enter")

                assert look("!!EduGame.look") is bold and look("!!document.getElementById('edugame-look')") is bold
                assert look("document.documentElement.getAttribute('data-look')") == ("bold" if bold else None)
                assert page.locator("button.level .eg-mark").count() == (3 if bold else 0)
                assert page.locator(".eg-progress img").count() == (3 if bold else 0)
                shot("1-levels")
                page.locator("button.level").first.click()
                page.locator("#answer").wait_for()
                assert look("!!row.closest('.eg-header')") is bold, style + ": the row and the header"
                answer(False)
                shot("2-round")
                # How the answer went is in words, with a sign: never only a colour or a face
                assert page.locator("#feedback").inner_text().replace("\n", " ").startswith("\u2717")
                assert "Not quite" in page.locator("#feedback").inner_text()
                if bold:
                    chick = page.locator("#mascot")
                    assert chick.get_attribute("data-face") == "wrong" and chick.get_attribute("alt") == ""
                    assert chick.evaluate("i => getComputedStyle(i).animationName") == "none", "less motion: no pop"
                    page.wait_for_function("document.fonts.check('20px \"Quick Sums title\"')")
                    # A phone: the row over the game, Back by its arrow with its name kept for screen readers, the answer
                    # over the board; on its side, in the header with the game's name out of the way.
                    page.set_viewport_size({"width": 360, "height": 740})
                    page.wait_for_function("document.getElementById('row').parentNode.id === 'bar'")
                    assert look("document.getElementById('feedback').parentNode.id") == "over"
                    assert page.locator("#quit").get_attribute("aria-label") == "Levels"
                    assert look("document.documentElement.scrollWidth <= innerWidth && document.documentElement.scrollHeight <= innerHeight")
                    shot("3-phone")
                    page.set_viewport_size({"width": 740, "height": 360})
                    page.wait_for_function("document.getElementById('row').closest('.eg-header') !== null")
                    assert page.locator(".eg-header .eg-title").is_hidden()
                    page.set_viewport_size({"width": 1366, "height": 768})
                    page.wait_for_function("!document.body.classList.contains('eg-small')")
                answer()
                if bold:
                    assert page.locator("#mascot").get_attribute("data-face") == "right"
                for _ in range(8):
                    answer()
                page.locator("#done:not([hidden])").wait_for()
                assert page.locator("#done-right").inner_text() == "9 of 10"
                assert page.locator("#done-badge").is_visible() is bold
                assert look("!!row.closest('.eg-header')") is False, "the row leaves the header with the game"
                shot("4-passed")
                page.locator("#to-levels").click()
                first = page.locator("button.level").first
                assert "Passed" in first.inner_text() and first.locator(".eg-badge").count() == (1 if bold else 0)
                assert page.locator("#done-count").inner_text().strip() == "1 of 3 levels passed"
                page.locator("button.level").nth(1).click()
                for _ in range(10):
                    answer(False)
                page.locator("#done:not([hidden])").wait_for()
                assert page.locator("#done-badge").is_hidden()
                if bold:
                    assert page.locator("#done-mascot").get_attribute("data-face") == "lost"
            finally:
                page.close()
                server.shutdown()
        assert not errors, errors
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots")
    args = parser.parse_args()
    shots = args.screenshots
    if shots:
        os.makedirs(shots, exist_ok=True)
    hunt, hunt_url = serve(NUMBER_HUNT)
    saved, saved_url = serve(SAVED)
    lessons, lessons_url = serve(LESSONS)
    memory, memory_url = serve(MEMORY)
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 860})
            page.on("pageerror", lambda e: errors.append("page: %s" % e))
            page.on("console", lambda m: m.type == "error" and errors.append("console: %s" % m.text))
            check_scorm(page, hunt_url, shots)
            check_french(page, hunt_url)
            check_local_save(page, saved_url, shots)
            check_late_scorm(page, saved_url)
            check_save_problem(page, saved_url, shots)
            check_lessons(page, lessons_url)
            check_never_finishes(page)
            check_options(browser, memory_url, shots)
            # Phone width: the test page and the games fit.
            phone = browser.new_page(viewport={"width": 390, "height": 800}, is_mobile=True)
            test_page(phone, hunt_url, "scorm").locator("#btn-start").wait_for()
            assert phone.evaluate("document.documentElement.scrollWidth") <= 390
            phone.close()
            for folder in (SAVED, os.path.join(TEMPLATES, "scored"), NUMBER_HUNT):
                check_play_steps(browser, folder, None)
            check_look(browser, shots)
            check_screens(browser)
            check_pages_counting(browser, shots)
            check_front_page(browser, shots)
            check_site(browser, shots)
            check_starter_menu(browser, shots)
            check_menu_sections(browser, shots)
            check_menu_order(browser)
            check_edugame_hub(browser, shots)
            browser.close()
        check_screens_command()
    finally:
        hunt.shutdown()
        saved.shutdown()
        lessons.shutdown()
        memory.shutdown()
    if errors:
        print("\n".join(errors))
        sys.exit("Browser errors (see above).")
    print("Edugame browser test passed.")


if __name__ == "__main__":
    main()
