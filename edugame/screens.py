"""
edugame screens: every screen of a game, each one button away, in each theme, language, and size (docs/SCREENS.md).

    edugame screens my-game                     opens the page in your browser
    edugame screens my-game --out DIR           puts it in a folder instead, to share
    edugame screens my-game --check             opens every screen at every size, and fails if one doesn't fit or has an error
    edugame screens my-game --check --long-words        the same, with every word about 40% longer

The game here is a copy, with runtime/screens.js and the game's own tests/screens.js added: no zip has them, nor does the game on
its website. With "pages": {"screens": true} in edugame.json, the game's website has the page too, at screens/ (pages.py).

Standard library only, apart from Playwright (imported for --check).
"""
import functools
import http.server
import json
import os
import re
import shutil
import tempfile
import threading

from . import build, review

#: The game's own screens, in its folder. Never in the zip (the tests folder isn't part of a game).
LIST = "tests/screens.js"
#: The devices on the page: {id: [name, width, height]}, in CSS pixels.
SIZES = {"phone": ["Phone", 390, 780], "small": ["Small phone", 360, 560], "side": ["Phone on its side", 740, 360],
         "tablet": ["Tablet", 768, 1024], "laptop": ["Laptop", 1366, 620], "computer": ["Computer", 1280, 720]}
#: How many packages get screens when edugame.json doesn't say which.
PACKAGES = 1
NOT_NEEDED = ("imsmanifest.xml", "rachel-index.php", "rachel-icon.png", "edugame-hub.json")
HELPER_TAG = re.compile(r"""<script[^>]*\ssrc=["'](?:[^"']*/)?edugame\.js["']""")


def settings(project):
    """pages.screens from edugame.json: {} for true, or None when the website has no screens page."""
    given = (project.data.get("pages") or {}).get("screens")
    return None if not given else {} if given is True else given


def chosen_packages(project, only=None):
    """The ids of the packages that get screens: `only`, or pages.screens.packages, or the first ([None]: no packages)."""
    ids = [p["id"] for p in project.packages()]
    if not ids:
        return [None]
    if only:
        return [only]
    return (settings(project) or {}).get("packages") or ids[:PACKAGES]


def _copy(project, folder):
    """A playable copy of the game (or one package) with the kit's and the game's screens scripts."""
    for name, data in build.entries(project, screens=True, id=project.id + ".screens"):
        if name in NOT_NEEDED:
            continue
        path = os.path.join(folder, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    with open(os.path.join(build.RUNTIME, "screens.js"), encoding="utf-8") as f:
        script = f.read()
    with open(os.path.join(folder, "edugame-screens.js"), "w", encoding="utf-8") as f:     # the kit's words, for long words
        f.write("window.EDUGAME_KIT_WORDS = %s;\n%s" % (json.dumps({c: review.kit_words_in(c) for c in project.languages}, ensure_ascii=False), script))
    own = os.path.join(project.folder, *LIST.split("/"))
    if os.path.isfile(own):
        shutil.copy(own, os.path.join(folder, "edugame-screens-own.js"))
    entry = os.path.join(folder, *project.entry.split("/"))
    with open(entry, encoding="utf-8") as f:
        html = f.read()
    at = HELPER_TAG.search(html)
    if not at:
        raise ValueError("%s doesn't load edugame.js with a <script src> tag." % project.entry)
    up = "../" * project.entry.count("/")
    added = '<script src="%sedugame-screens.js"></script>\n' % up
    if os.path.isfile(own):
        added += '<script src="%sedugame-screens-own.js"></script>\n' % up
    with open(entry, "w", encoding="utf-8") as f:
        f.write(html[:at.start()] + added + html[at.start():])


def make(project, folder, package=None, site=False, report=None):
    """Writes the screens page into `folder` (index.html, and the game's copies beside it). ``report``: pages.report_config(), for
    the page's "Report a problem"."""
    os.makedirs(folder, exist_ok=True)
    packages = []
    for pid in chosen_packages(project, package):
        v = project.variant(pid) if pid else project
        name = "game-" + pid if pid else "game"
        shutil.rmtree(os.path.join(folder, name), ignore_errors=True)
        _copy(v, os.path.join(folder, name))
        packages.append({"id": pid or "game", "title": v.title, "folder": name})
    codes = [c for c in project.languages]
    names = [{"code": c, "name": ((project.strings.get(c) or {}).get("_language") or {}).get("name") or c} for c in codes]
    data = {"title": project.title, "entry": project.entry, "languages": names, "packages": packages, "sizes": SIZES, "site": site}
    script = ""
    if report:
        script = "<script>window.EDUGAME_REPORT = %s;</script>\n<script src=\"edugame-report.js\"></script>" % json.dumps(
            dict(report, screens=True), ensure_ascii=False).replace("</", "<\\/")
        shutil.copy(os.path.join(build.RUNTIME, "report.js"), os.path.join(folder, "edugame-report.js"))
    with open(os.path.join(build.RUNTIME, "screens.html"), encoding="utf-8") as f:
        page = f.read()
    title = project.title.replace("&", "&amp;").replace("<", "&lt;")
    page = page.replace("{title}", title).replace("{report}", script).replace("{data}", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(page)
    return [p["folder"] for p in packages]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(folder, port=0):
    """Serves a folder on this computer only: (server, its address). Call server.shutdown() when done."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(_Quiet, directory=folder))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_port


def address(base, folder, entry="index.html", **asked):
    """One screen's own address, without the page around it: address(base, "game", screen="solved", theme="dark", lang="fr")."""
    return base + folder + "/" + entry + "#" + "&".join("%s=%s" % pair for pair in asked.items())


def check(project, folder, folders, shots=None, say=print, long_words=False):
    """Opens every screen in each theme, language, and size (with long words, if asked). Returns what's wrong, as a list."""
    from playwright.sync_api import TimeoutError as TooLong, sync_playwright

    problems, seen = [], 0
    server, base = serve(folder)
    if shots:
        os.makedirs(shots, exist_ok=True)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for name in folders:
                languages = project.variant(name[len("game-"):]).languages if name != "game" else project.languages
                listing = browser.new_page()
                listing.goto(address(base, name, project.entry))
                listing.locator("html[data-screen], html[data-screen-error]").wait_for(timeout=30000)
                screens = listing.evaluate("() => EduGameScreens.list()")
                listing.close()
                for size, (_, width, height) in SIZES.items():
                    page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                    what = [""]
                    page.on("pageerror", lambda e: problems.append("%s: %s" % (what[0], e)))
                    for s in screens:
                        for theme in ("light", "dark"):
                            for lang in languages:
                                what[0] = "-".join(([name[len("game-"):]] if name != "game" else []) + [s["id"], size, theme, lang])
                                page.goto("about:blank")
                                page.goto(address(base, name, project.entry, screen=s["id"], theme=theme, lang=lang,
                                                  **({"words": "long"} if long_words else {})))
                                seen += 1
                                try:
                                    page.locator("html[data-screen], html[data-screen-error]").wait_for(timeout=30000)
                                except TooLong:
                                    problems.append("%s never opened" % what[0])
                                    continue
                                wrong = page.evaluate("document.documentElement.getAttribute('data-screen-error')")
                                if wrong:
                                    problems.append("%s didn't open: %s" % (what[0], wrong))
                                wide, tall = page.evaluate("""() => { const r = document.documentElement;
                                    return [r.scrollWidth - innerWidth, r.scrollHeight - innerHeight]; }""")
                                if wide > 0:
                                    problems.append("%s is %d pixels too wide" % (what[0], wide))
                                if tall > 0 and s["fits"]:
                                    problems.append("%s is %d pixels too tall" % (what[0], tall))
                                if shots:
                                    page.screenshot(path=os.path.join(shots, what[0] + ".png"))
                    page.close()
            browser.close()
    finally:
        server.shutdown()
    say("Opened %d screens." % seen)
    return problems


def run(project, out=None, do_check=False, shots=None, port=0, package=None, browser=True, long_words=False):
    """The `edugame screens` command. Returns its exit code."""
    folder = out or tempfile.mkdtemp(prefix="edugame-screens-")
    folders = make(project, folder, package)
    if out and not do_check:
        print("Made %s" % os.path.join(folder, "index.html"))
        return 0
    try:
        if do_check:
            problems = check(project, folder, folders, shots, long_words=long_words)
            for x in problems:
                print("  " + x)
            print("%d problem(s)." % len(problems) if problems else "Every screen opens and fits.")
            return 1 if problems else 0
        server, base = serve(folder, port)
        print("%s's screens: %s  (press Ctrl+C to stop)" % (project.title, base))
        if browser:
            import webbrowser
            webbrowser.open(base)
        threading.Event().wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if not out:
            shutil.rmtree(folder, ignore_errors=True)
