"""
A GitHub Pages site for a game. Standard library only. What the site's bare address shows depends on the game:

* **A game with packages and a menu page** (``"pages": {"menu": {"page": "menu.html"}}``) gets a site of pages
  (build_site, docs/platforms/GITHUB_PAGES.md): each package in each language at its own address, and the game's
  menu for each language.
* **A full-screen game** (``"pages": {"front": {...}}``, like Bobo na Mi and Plenty Heaps) gets a front page: the
  kit's header (icon, title and the buttons pages.front.buttons names), a Play button for each language, "Download
  {game}" and the kit's footer. The game is at play/.
* **Any other game** opens straight into the game at the bare address. The kit adds "Download {game}" and its
  footer at the bottom of the game's page (or fills the page's own data-eg="get" and data-eg="footer"). Old links
  to play/ go there too.

(A game with packages but no menu page still gets the front page of before, listing them: give it a menu.)

    site/
      index.html         the game (or the front page, or the menu in the visitor's language)
      play/              old links: go to the game (a full-screen game: the game itself)
      screens/           every screen of the game, with "pages": {"screens": true} (screens.py)
      .nojekyll          tells GitHub Pages to serve the files as they are

Visits can be counted with GoatCounter (goatcounter.com), which uses no cookies. Its script is added **only here**,
on every page of the site: never to the zips for Kolibri, learning systems, RACHEL, Sugarizer or Kiwix, nor to the
standalone copy (build.py refuses to write a release file that has it). The GoatCounter code comes from
``--goatcounter``, the GOATCOUNTER_CODE environment variable (the workflow sets it from a repository variable), or
``"pages": {"goatcounter": "..."}`` in edugame.json.

With counting on, each page view is counted (GoatCounter sees the path, like /my-game/), and so are rounds: the
save helper announces "edugame:start" and "edugame:finish" on the page, and the script here counts them as events.
Every place on a page marked data-eg="views" (the kit's footer has one; a game can put one beside a credits line)
then shows "Views for this page: 1,234 · stats by GoatCounter", read from GoatCounter's public counter, with the last
part linking to the page on the dashboard. It stays empty until the count loads, and needs GoatCounter's settings
for a public dashboard and for visitor counts. The helper only leaves the empty place: the words and the script
are this file's, so no release file has them.

The site of pages also comes as one standalone copy (``standalone_zip``, <game>-standalone-<version>.zip): a single
index.html that shows each page at #en/lesson-03, to use without Kolibri or the internet, since pages opened from a
folder (file://) can't share a save in every browser.

    site/                   (a game with a menu)
      index.html            goes to the menu in the visitor's language
      en/index.html         the menu in English (the game's menu page)
      en/lesson-03/         a package in English
      en-gb/lesson-03/      the same package in British English
      play/lesson-03/       old addresses: go to the new one
"""
import json
import os
import re
import shutil
from xml.sax.saxutils import escape, quoteattr

from . import __version__, build, look, platforms, screens

GOATCOUNTER_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,49}$")


def goatcounter_code(project, given=None):
    """The GoatCounter code to use, or None for no counting."""
    code = given or os.environ.get("GOATCOUNTER_CODE") or ((project.data.get("pages") or {}).get("goatcounter"))
    if not code:
        return None
    code = code.strip().lower()
    if not GOATCOUNTER_RE.match(code):
        raise ValueError("A GoatCounter code is the part before .goatcounter.com, like 'togetherings'.")
    return code


def tracker(code, events=True):
    """GoatCounter's script, and (with events) counting of rounds the save helper announces."""
    out = ('<!-- Visits are counted with GoatCounter (no cookies). Only on GitHub Pages, never in the game zips. -->\n'
           '<script data-goatcounter=%s async src="//gc.zgo.at/count.js"></script>\n'
           % quoteattr("https://%s.goatcounter.com/count" % code))
    if events:
        out += ('<script>\n'
                '  (function () {\n'
                '    function count(name) {\n'
                '      if (window.goatcounter && window.goatcounter.count) {\n'
                '        window.goatcounter.count({ path: location.pathname.replace(/[^/]*$/, "") + name, title: name, event: true });\n'
                '      }\n'
                '    }\n'
                '    document.addEventListener("edugame:start", function () { count("round-started"); });\n'
                '    document.addEventListener("edugame:finish", function () { count("round-finished"); });\n'
                '  })();\n'
                '</script>\n')
    return out


#: "Report a problem", at the top of the website (docs/REPORTS.md)
REPORT_FILE = "edugame-report.js"
EMAIL_RE = re.compile(r"^[^@\s?&]+@[^@\s?&]+\.[^@\s?&]+$")
FORM_RE = re.compile(r"^[\w.-]+\.ya?ml$")


def report_config(project, repo):
    """Where "Report a problem" sends people: None when the website has none (no --repo, or "pages": {"report": false}).
    The form and the email are in edugame.json, or for every game at once in EDUGAME_ISSUE_FORM and EDUGAME_REPORT_EMAIL (the
    workflow sets them from GitHub's variables of those names)."""
    given = (project.data.get("pages") or {}).get("report", True)
    if not repo or given is False:
        return None
    given = given if isinstance(given, dict) else {}
    form = given.get("form") or os.environ.get("EDUGAME_ISSUE_FORM") or None
    email = given.get("email") or os.environ.get("EDUGAME_REPORT_EMAIL") or None
    if form and not FORM_RE.match(form):
        raise ValueError("EDUGAME_ISSUE_FORM is a form's file name in .github/ISSUE_TEMPLATE, like problem.yml.")
    if email and not EMAIL_RE.match(email):
        raise ValueError("EDUGAME_REPORT_EMAIL must be an email address.")
    return {"repo": repo, "form": form, "email": email, "title": project.title, "id": project.id, "version": project.version,
            "kit": __version__}


def add_report(site, config):
    """Puts the script at the top of a finished site, and loads it on every page with the save helper, before any other script, so
    it sees their errors. The screens page has a link of its own."""
    with open(os.path.join(build.RUNTIME, "report.js"), encoding="utf-8") as f:
        script = f.read()
    _write(os.path.join(site, REPORT_FILE),
           ("window.EDUGAME_REPORT = %s;\n%s" % (json.dumps(config, ensure_ascii=False, sort_keys=True), script)).encode("utf-8"))
    for root, folders, names in os.walk(site):
        if root == site:
            folders[:] = [f for f in folders if f != "screens"]
        for name in names:
            if not name.endswith(".html"):
                continue
            path = os.path.join(root, name)
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if not screens.HELPER_TAG.search(html):
                continue
            at = re.search(r"<script\b", html).start()
            src = os.path.relpath(os.path.join(site, REPORT_FILE), root).replace(os.sep, "/")
            with open(path, "w", encoding="utf-8") as f:
                f.write(html[:at] + '<script src="%s"></script>\n' % src + html[at:])


def views(code):
    """The front page footer's place for the page's views, filled in by VIEWS_SCRIPT once GoatCounter answers."""
    return ' <span data-eg="views"></span>'


#: Fills every data-eg="views" place on the page (the kit's footer has one; a game can put others, like beside a map's
#: credits) with "Views for this page: 1,234 · stats by GoatCounter", from GoatCounter's public counter, the last part
#: linking to this page on the dashboard. Places that appear later (a footer the helper fills, a map opened) get it too.
#: Stays empty if the counter can't be read (no script, an ad blocker, or a page with no views yet). The website's
#: alone: it's added to each page here, never to a release file.
VIEWS_SCRIPT = """<script>
  (function () {
    var tries = 0, line = null;
    if (!window.XMLHttpRequest || !document.querySelectorAll) return;
    function word(key, english, vars) {     // the kit's word, in the page's language
      var E = window.EduGame, w = E && E.t ? E.t(key, vars) : key;
      return w === key ? english : w;
    }
    function fill() {
      if (!line) return;
      var id = line.n + " " + (document.documentElement.lang || "en");
      var places = document.querySelectorAll("[data-eg=views]");
      for (var i = 0; i < places.length; i++) {
        var p = places[i];
        if (p.getAttribute("data-views") === id) continue;
        p.setAttribute("data-views", id);
        while (p.firstChild) p.removeChild(p.firstChild);
        p.appendChild(document.createTextNode(word("kit.views", "Views for this page: " + line.text, { n: line.text }) + " \\u00b7 "));
        var a = document.createElement("a");
        a.href = line.href;
        a.textContent = word("kit.views_stats", "stats by GoatCounter", { name: "GoatCounter" });
        p.appendChild(a);
      }
    }
    function show() {
      var gc = window.goatcounter, tag = document.querySelector("script[data-goatcounter]");
      if (!gc || !gc.get_data || !tag) {
        if (++tries < 50) setTimeout(show, 200);
        return;
      }
      var base = tag.getAttribute("data-goatcounter").replace(/count$/, ""), path = gc.get_data().p;
      var x = new XMLHttpRequest();
      x.open("GET", base + "counter/" + encodeURIComponent(path) + ".json");
      x.onload = function () {
        var n;
        try { n = String(JSON.parse(x.responseText).count).replace(/[^0-9]/g, ""); } catch (e) { return; }
        if (x.status !== 200 || !n) return;
        var lang = document.documentElement.lang || "en";
        line = { n: n, text: Number(n).toLocaleString(lang),
                 href: base + "?filter=" + encodeURIComponent("at:start at:end in:path " + path) };
        fill();
        if (window.MutationObserver) new MutationObserver(fill).observe(document.body, { childList: true, subtree: true });
      };
      x.send();
    }
    show();
  })();
</script>
"""


def site_icons(project, target):
    """Writes the tab icon (favicon.svg, and favicon-32.png) and the icon phones keep when a visitor adds the site
    to their home screen (apple-touch-icon.png, 180 pixels) at the site's top. Returns them as (rel, file, extra
    attributes) for icon_links. PNGs need rsvg-convert; without it, only favicon.svg."""
    from . import icons
    if project.icon and project.icon.endswith(".svg"):
        with open(os.path.join(project.folder, project.icon), "rb") as f:
            data = f.read()
    else:
        data = platforms.plain_icon_svg(project).encode("utf-8")
    os.makedirs(target, exist_ok=True)
    with open(os.path.join(target, "favicon.svg"), "wb") as f:
        f.write(data)
    links = [("icon", "favicon.svg", ' type="image/svg+xml"')]
    for name, size, rel, attrs in (("favicon-32.png", 32, "icon", ' sizes="32x32" type="image/png"'),
                                   ("apple-touch-icon.png", 180, "apple-touch-icon", "")):
        png = icons.png_bytes(data, size)
        if png:
            with open(os.path.join(target, name), "wb") as f:
                f.write(png)
            links.append((rel, name, attrs))
    return links


def icon_links(links, prefix=""):
    """<link> tags for site_icons' files, from a page ``prefix`` (like "../") below the site's top."""
    return "".join('<link rel="%s" href="%s%s"%s>\n' % (rel, prefix, name, attrs) for rel, name, attrs in links)


def _inject(html, snippet):
    """Put the snippet just before </head> (or at the start, for a page without one)."""
    at = html.lower().rfind("</head>")
    return html[:at] + snippet + html[at:] if at >= 0 else snippet + html


def _language_name(project, code):
    """The language's name in itself ("Français"), from _language in lang/<code>.json."""
    info = project.strings.get(code, {}).get("_language")
    name = info.get("name") if isinstance(info, dict) else None
    return name or code


def _play_links(project, href, key=None):
    """The Play button, and (with several languages) a link to play in each, named in that
    language ("English · Français"). Not the game's title in each language: many games keep
    one name in every language (Bobo na Mi, Plenty Heaps), and the links would all look alike.
    The helper puts "Play" and "Play in:" in the visitor's language (kit.play, kit.play_in)."""
    out = '<a class="play" href="%s" data-t="kit.play">Play</a>\n' % escape(href)
    if len(project.languages) > 1:
        out += '<p class="langs"><span data-t="kit.play_in">Play in:</span> ' + " · ".join(
            '<a href="%s?lang=%s" lang="%s">%s</a>' % (escape(href), escape(code), escape(code), escape(_language_name(project, code)))
            for code in project.languages) + "</p>\n"
    return out


def _front_config(project, play, repo):
    """The script, run before the helper on the front page, that makes the game's config (from play/) the front
    page's: its header, buttons and Options (pages.front), the icon from play/, and where to download the game."""
    front = project.front or {}
    options = {"theme": (project.data.get("options") or {}).get("theme", "auto"), "header": True,
               "buttons": front.get("buttons", ["how_to_play", "about"]),
               "panel": front.get("options", ["appearance", "text_size", "language"])}
    return ("<script>\n"
            "  (function (c) {\n"
            "    if (!c) return;\n"
            "    c.front = true;\n"
            "    c.options = %s;\n"
            "    c.links = %s;\n"
            "    if (c.icon) c.icon = %s + c.icon;\n"
            "    delete c.package; delete c.site;\n"
            "  })(window.EDUGAME_CONFIG);\n"
            "</script>\n" % (json.dumps(options), json.dumps(site_links(project, repo)), json.dumps(play)))


def _front_keys(project):
    """The front page's keys (pages.front.keys) for its How to play: shown, never run (the game isn't here)."""
    parts = (project.front or {}).get("keys", [])
    if not parts:
        return ""
    calls = "".join("  EduGame.addKeys(%s);\n" % json.dumps(dict(part, id="front-%d" % i), ensure_ascii=False)
                    for i, part in enumerate(parts))
    return "<script>\n" + calls + "</script>\n"


#: The front page of a game on the bold look: its words are on the look's page, and Download and the packages on its paper.
FRONT_LOOK = """<style>
  body, .desc, .note, .langs, footer { color: var(--eg-on-page); font-family: var(--eg-body-font); }
  .play { background: var(--eg-next); color: var(--eg-on-next); border: 2px solid var(--eg-edge); }
  .play:hover, .play:focus-visible { background: var(--eg-hover); color: var(--eg-on-hover); }
  .play:focus-visible { outline-color: var(--eg-head-focus); }
  .get, .package { background: var(--eg-paper); color: var(--eg-ink); border-radius: 16px; }
  .get h2, .package h2 { font-family: var(--eg-title-font); font-weight: 400; color: var(--eg-title); }
  .package .note, .package .langs { color: var(--eg-quiet); }
</style>
"""


def front_page(project, repo=None, counter="", packages=None, links="", code=None):
    """The front page (index.html) of a full-screen game, or of a game with packages and no menu.
    ``packages``: [(package's project, its folder)] for a game with packages. ``code``: the GoatCounter code, for
    the footer's views. The helper (from play/) draws the header and fills Download and the footer, in the
    visitor's language."""
    if packages:
        lang_links = "".join(
            '<section class="package">\n<h2%s>%s</h2>\n<p%s>%s</p>\n%s</section>\n' % (
                ' data-t="%s"' % escape(v.package["title"]) if v.package.get("title") else "", escape(v.title),
                ' data-t="%s"' % escape(v.package["description"]) if v.package.get("description") else "",
                escape(v.description), _play_links(v, "play/%s/" % folder))
            for v, folder in packages)
        play = "play/%s/" % packages[0][1]
    else:
        lang_links = _play_links(project, "play/")
        play = "play/"
    kind = "kit.kept_saved" if project.type == "saved" else "kit.kept_scored"
    kind_text = "Your progress is kept in this browser." if project.type == "saved" else \
        "Your results are kept in this browser."
    return """<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content=%(desc_attr)s>
%(links)s<style>
  :root { --bg: #f6f7f8; --panel: #fff; --text: #1d232b; --muted: #5a6470; --eg-panel: #fff; --eg-text: #1d232b; }
  [data-theme=dark] { --bg: #14171b; --panel: #1d2127; --text: #e9edf1; --muted: #a5afba; }
  * { box-sizing: border-box; }
  body { margin: 0; font: 1.0625rem/1.55 var(--eg-text-font, system-ui, sans-serif); background: var(--bg); color: var(--text); }
  main { max-width: 40rem; margin: 0 auto; padding: 1.5rem 16px 1rem; }
  .desc { font-size: 1.15rem; color: var(--muted); margin-top: 0; }
  .play { display: inline-block; margin: .75rem 0 .5rem; padding: .75rem 1.6rem; border-radius: 12px;
          background: var(--eg-accent); color: var(--eg-on-accent, #fff); font-weight: 600; font-size: 1.1rem; text-decoration: none; }
  .play:focus-visible { outline: 3px solid var(--text); outline-offset: 3px; }
  .note, .langs { color: var(--muted); font-size: .95rem; }
  a { color: inherit; }
  .package { margin-top: 1.25rem; padding: .25rem 1.25rem 1rem; background: var(--panel); border-radius: 12px; }
  .package h2 { font-size: 1.15rem; margin: .5rem 0 .25rem; }
  .package p { margin: .25rem 0; }
  .get { margin-top: 2.5rem; padding: 1rem 1.25rem; background: var(--panel); border-radius: 12px; }
  .get h2 { font-size: 1.15rem; margin: .25rem 0; }
  .get[hidden] { display: none; }
  footer { max-width: 40rem; margin: 1rem auto 2rem; padding: 0 16px; color: var(--muted); font-size: .85rem; }
</style>
%(look)s%(counter)s</head>
<body>
<main>
<p class="desc" data-t="description">%(desc)s</p>
%(langs)s
<p class="note" data-t="%(kind)s">%(kind_text)s</p>
<section class="get" data-eg="get" hidden></section>
</main>
<footer data-eg="footer">Made with <a href="https://github.com/togetherings-org/edugame-kit">Edugame Kit</a>.%(views)s</footer>
<script src="%(play)sedugame-config.js"></script>
%(config)s<script src="%(play)sedugame.js"></script>
%(keys)s%(views_script)s</body>
</html>
""" % {
        "lang": escape(project.language), "title": escape(project.title), "desc": escape(project.description),
        "desc_attr": quoteattr(project.description), "langs": lang_links, "links": links, "play": escape(play),
        "kind": kind, "kind_text": kind_text, "counter": counter, "look": FRONT_LOOK if look.is_bold(project.data) else "",
        "views": views(code) if counter and code else "",
        "config": _front_config(project, play, repo), "keys": _front_keys(project),
        "views_script": VIEWS_SCRIPT if counter and code else "",
    }


def _site_game(project, folder, counter, head="", **extra):
    """One playable copy of the game, for the web only: ``head`` and ``counter`` go into its page's head, ``extra``
    into its config (like links)."""
    os.makedirs(folder, exist_ok=True)
    for name, data in build.entries(project, **extra):
        # The platform files would just confuse visitors.
        if name in PLATFORM_FILES:
            continue
        _write(os.path.join(folder, *name.split("/")), data)
    if counter or head:
        entry = os.path.join(folder, *project.entry.split("/"))
        with open(entry, encoding="utf-8") as f:
            html = f.read()
        with open(entry, "w", encoding="utf-8") as f:
            f.write(_inject(html, head + counter))


def build_pages(project, target, goatcounter=None, repo=None, events=True):
    """Write the site into ``target`` (emptied first). Returns the GoatCounter code used, or None.

    A game with a menu page (pages.menu) gets a site of pages (build_site); a full-screen game (pages.front), or a
    game with packages and no menu, a front page with the game at play/; any other game opens straight into the game.
    """
    code = goatcounter_code(project, goatcounter)
    counter = tracker(code, events) + VIEWS_SCRIPT if code else ""
    if os.path.isdir(target):
        shutil.rmtree(target)
    # Built in a folder of its own, then moved into place: the target is often inside the game's folder
    # (game-pages.yml: "edugame pages . -o _site"), and pages built there would be copied into the next ones.
    import tempfile
    work = tempfile.mkdtemp(prefix="edugame-pages-")
    try:
        _build_pages(project, os.path.join(work, "site"), code, counter, repo)
        report = report_config(project, repo)
        if report:
            add_report(os.path.join(work, "site"), report)
        if screens.settings(project) is not None:
            screens.make(project, os.path.join(work, "site", "screens"), site=True, report=report)     # linked from "Download {game}" (site_links)
        shutil.move(os.path.join(work, "site"), target)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return code


def _build_pages(project, target, code, counter, repo):
    os.makedirs(target)
    if project.menu and project.packages():
        build_site(project, target, counter, repo=repo)
        return
    play = os.path.join(target, "play")
    packages = []
    if project.packages() or project.front is not None:
        if project.packages():
            for pkg in project.packages():
                packages.append((project.variant(pkg["id"]), pkg["id"]))
        links = site_icons(project, target)
        for v, folder in packages:
            _site_game(v, os.path.join(play, folder), counter, icon_links(links, "../../"))
        if not packages:
            _site_game(project, play, counter, icon_links(links, "../"))
        # The front page has its own views script (after its footer); the tracker alone here
        front_counter = tracker(code) if code else ""
        with open(os.path.join(target, "index.html"), "w", encoding="utf-8") as f:
            f.write(front_page(project, repo, front_counter, packages, icon_links(links), code))
        kind = "front"
    else:
        # The game itself at the bare address, with where to download it (config.links)
        _site_game(project, target, "", links=site_links(project, repo, "../" * project.entry.count("/")))
        links = site_icons(project, target)
        entry = os.path.join(target, *project.entry.split("/"))
        prefix = os.path.relpath(target, os.path.dirname(entry)).replace(os.sep, "/") + "/"
        prefix = "" if prefix == "./" else prefix
        with open(entry, encoding="utf-8") as f:
            html = f.read()
        with open(entry, "w", encoding="utf-8") as f:
            f.write(_inject(html, icon_links(links, prefix) + counter))
        if project.entry != "index.html":
            _write(os.path.join(target, "index.html"),
                   _redirect_page(project.title, "location.replace(%s + location.search + location.hash);"
                                  % json.dumps(project.entry), project.entry).encode("utf-8"))
        # Old links to play/ (with ?lang=): to the game
        _write(os.path.join(play, "index.html"), _redirect_page(
            project.title, "location.replace('../' + location.search + location.hash);", "../").encode("utf-8"))
        kind = "game"
    open(os.path.join(target, ".nojekyll"), "w").close()
    with open(os.path.join(target, "site.json"), "w", encoding="utf-8") as f:
        json.dump({"game": project.id, "version": project.version, "goatcounter": bool(code), "kind": kind,
                   "packages": [folder for _, folder in packages]}, f)


# ------------------------------------------------------------------ a site with a menu

PLATFORM_FILES = ("imsmanifest.xml", "rachel-index.php", "rachel-icon.png", "edugame-hub.json")


def address(code):
    """A language's part of the address: its code in lower case (en-GB -> en-gb)."""
    return code.lower()


def site_plan(project, languages=None):
    """The site's pages: {language: [package, ...]}, in the game's order, for the languages asked for."""
    codes = list(languages) if languages else list(project.languages)
    unknown = [c for c in codes if c not in project.languages]
    if unknown:
        raise ValueError("This game isn't in %s (it's in %s)." % (", ".join(unknown), ", ".join(project.languages)))
    return [(code, [p for p in project.packages() if code in project.package_languages(p)]) for code in codes]


def _page_path(code, pkg=None):
    return address(code) + "/" + (pkg["id"] + "/" if pkg else "")


def site_links(project, repo=None, top=""):
    """Where to get the game: the latest release and the code on GitHub (with --repo), and the standalone copy's file.
    (links.offline is the same file, for menus written before 0.3.12.) ``top``: the way from the page to the site's top, for the link to
    the screens page (None: the standalone copy, which hasn't got one)."""
    base = "https://github.com/%s" % repo if repo else None
    standalone = standalone_name(project) if project.menu and project.packages() else None
    return {"release": base + "/releases/latest" if base else None, "code": base,
            "standalone": standalone, "offline": standalone,
            **({"screens": top + "screens/"} if top is not None and screens.settings(project) is not None else {})}


def site_config(project, plan, code, pkg, mode, repo=None):
    """config.site for one page: where the other pages are (relative addresses, or #addresses offline)."""
    depth = 2 if pkg else 1

    def url(to_code, to_pkg=None):
        if mode == "hash":
            return "#" + address(to_code) + ("/" + to_pkg["id"] if to_pkg else "")
        return "../" * depth + _page_path(to_code, to_pkg)

    mine = dict(plan)[code]
    langs = []
    for other, pkgs in plan:
        same = pkg and next((p for p in pkgs if p["id"] == pkg["id"]), None)
        langs.append({"code": other, "name": _language_name(project, other), "url": url(other, same),
                      "packages": len(pkgs), "separate": other in project.separate_languages})
    listed = []
    for p in mine:
        v = project.variant(p["id"], [code])
        listed.append({"id": p["id"], "title": v.title, "description": v.description, "url": url(code, p),
                       "config": p.get("config", {})})
    nxt = None
    if pkg:
        ids = [p["id"] for p in mine]
        at = ids.index(pkg["id"])
        if at + 1 < len(mine):
            nxt = url(code, mine[at + 1])
    return {"mode": mode, "language": code, "address": address(code), "package": pkg["id"] if pkg else None,
            "home": url(code), "next": nxt, "languages": langs, "packages": listed,
            "links": site_links(project, repo, None if mode == "hash" else "../" * depth),
            # the menu's cards, "Coming soon" lines and headings' order (pages.menu.groups, .soon and .headings)
            "menu": {"groups": (project.menu or {}).get("groups", []), "soon": (project.menu or {}).get("soon", []),
                     "numbers": (project.menu or {}).get("numbers", "game"),
                     "number_keys": (project.menu or {}).get("number_keys", True),
                     "mark_keys": (project.menu or {}).get("mark_keys", False),
                     "headings": (project.menu or {}).get("headings", [])}}


def _page_variant(project, code, pkg):
    if pkg:
        return project.variant(pkg["id"], [code])
    v = project.variant(None, [code])
    v.for_menu = True
    return v


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


#: Picks the visitor's language: ?lang=, their last choice on the site, the browser's languages, the default.
#: SITE = {id, languages: [{code, address, packages: [ids]}]}. Old style ES5, like the helper.
CHOOSER = r"""
function egChoose(SITE) {
  var langs = SITE.languages, i, j;
  function low(c) { return String(c || "").replace(/_/g, "-").toLowerCase(); }
  function base(c) { return low(c).split("-")[0]; }
  function match(w) {
    w = low(w);
    if (!w) return null;
    for (i = 0; i < langs.length; i++) if (low(langs[i].code) === w || langs[i].address === w) return langs[i];
    for (j = 0; j < langs.length; j++) if (low(langs[j].code) === base(w)) return langs[j];
    for (j = 0; j < langs.length; j++) if (base(langs[j].code) === base(w)) return langs[j];
    return null;
  }
  var stored = null;
  try { stored = window.localStorage.getItem("edugame:" + SITE.id + ":language"); } catch (e) { /* storage blocked */ }
  var m = /[?&]lang=([A-Za-z0-9_-]+)/.exec(location.search);
  var tries = [m && m[1], stored].concat(navigator.languages || [navigator.language]);
  for (var k = 0; k < tries.length; k++) { var found = match(tries[k]); if (found) return found; }
  return langs[0];
}
function egHas(lang, pkg) {
  for (var i = 0; i < lang.packages.length; i++) if (lang.packages[i] === pkg) return true;
  return false;
}
"""


def _chooser_data(project, plan):
    return {"id": project.id, "languages": [{"code": c, "address": address(c), "packages": [p["id"] for p in pkgs]}
                                           for c, pkgs in plan]}


def _redirect_page(title, script, fallback):
    return """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<script>%s</script>
</head>
<body>
<p><a href="%s">%s</a></p>
</body>
</html>
""" % (escape(title), script, escape(fallback), escape(title))


def build_site(project, target, counter="", languages=None, repo=None):
    """The site of pages, written into ``target`` (which must be empty or missing)."""
    plan = site_plan(project, languages)
    links = site_icons(project, target)
    made = []
    for code, pkgs in plan:
        for pkg in [None] + pkgs:
            v = _page_variant(project, code, pkg)
            folder = os.path.join(target, *_page_path(code, pkg).strip("/").split("/"))
            if os.path.isdir(folder):
                shutil.rmtree(folder)
            for name, data in build.entries(v, site=site_config(project, plan, code, pkg, "pages", repo)):
                if name in PLATFORM_FILES:
                    continue
                _write(os.path.join(folder, *name.split("/")), data)
            entry = os.path.join(folder, *project.entry.split("/"))
            if not pkg:
                # The menu: the game's menu page is this folder's index.html.
                shutil.move(os.path.join(folder, project.menu["page"]), os.path.join(folder, "index.html"))
                if project.entry != "index.html" and os.path.exists(entry):
                    os.remove(entry)
                entry = os.path.join(folder, "index.html")
            prefix = os.path.relpath(target, os.path.dirname(entry)).replace(os.sep, "/") + "/"
            with open(entry, encoding="utf-8") as f:
                html = f.read()
            with open(entry, "w", encoding="utf-8") as f:
                f.write(_inject(html, icon_links(links, prefix) + counter))
            made.append(_page_path(code, pkg))
    data = json.dumps(_chooser_data(project, plan))
    # The bare address: the menu in the visitor's language (old links with ?p=<package> go to that package).
    root = (CHOOSER + "var SITE = %s; var lang = egChoose(SITE);\n"
            "var p = /[?&]p=([a-z0-9-]+)/.exec(location.search);\n"
            "location.replace(lang.address + '/' + (p && egHas(lang, p[1]) ? p[1] + '/' : '') + location.hash);\n" % data)
    _write(os.path.join(target, "index.html"), _redirect_page(project.title, root, address(plan[0][0]) + "/").encode("utf-8"))
    # Old addresses (play/<package>/, before the menu): to the package in the visitor's language.
    for pkg in project.packages():
        script = "location.replace('../../?p=%s' + location.search.replace(/^\\?/, '&'));" % pkg["id"]
        _write(os.path.join(target, "play", pkg["id"], "index.html"),
               _redirect_page(project.title, script, "../../").encode("utf-8"))
    open(os.path.join(target, ".nojekyll"), "w").close()
    with open(os.path.join(target, "site.json"), "w", encoding="utf-8") as f:
        json.dump({"game": project.id, "version": project.version, "goatcounter": bool(counter),
                   "languages": {c: address(c) for c, _ in plan}, "pages": made}, f)
    return made


def _script_src(html, name, new):
    """Point the page's <script src="name"> at ``new``."""
    out, n = re.subn(r"""(<script[^>]*\ssrc=["'])%s(["'])""" % re.escape(name), r"\g<1>%s\g<2>" % new, html)
    if not n:
        raise ValueError("The page doesn't load %s with a <script src> tag." % name)
    return out


def standalone_name(project):
    return "%s-standalone-%s.zip" % (project.slug, project.version)


def standalone_entries(project, languages=None, repo=None):
    """The standalone copy: [(name, bytes)]. One index.html shows every page, chosen by #address:
    #en (the menu in English), #en/lesson-03 (a package). Every page's files are in one folder. It's also a
    RACHEL module: one entry on RACHEL's home page for the whole game (rachel-index.php)."""
    plan = site_plan(project, languages)
    files = {}
    configs = {}
    helper = None
    for code, pkgs in plan:
        for pkg in [None] + pkgs:
            v = _page_variant(project, code, pkg)
            key = address(code) + ("/" + pkg["id"] if pkg else "")
            for name, data in build.entries(v, site=site_config(project, plan, code, pkg, "hash", repo)):
                if name in PLATFORM_FILES:
                    continue
                if name == "edugame-config.js":
                    configs[key] = data
                elif name == "edugame.js":
                    helper = data
                elif name in (project.entry, project.menu["page"]):
                    continue   # the pages themselves are in site/pages.js
                else:
                    files[name] = data
    out = []
    names = {}
    for i, key in enumerate(sorted(configs)):
        names[key] = "site/page-%d.js" % i
        out.append((names[key], configs[key]))
    with open(os.path.join(project.folder, project.entry), encoding="utf-8") as f:
        game = f.read()
    with open(os.path.join(project.folder, project.menu["page"]), encoding="utf-8") as f:
        menu = f.read()
    data = _chooser_data(project, plan)
    data.update({"configs": names, "game": _script_src(game, "edugame-config.js", "{config}"),
                 "menu": _script_src(menu, "edugame-config.js", "{config}")})
    router = CHOOSER + r"""
(function () {
  var SITE = window.EDUGAME_SITE;
  var parts = location.hash.replace(/^#/, "").split("/");
  var lang = null, i;
  for (i = 0; i < SITE.languages.length; i++) if (SITE.languages[i].address === parts[0]) lang = SITE.languages[i];
  if (!lang) lang = egChoose(SITE);
  var pkg = parts[1] && egHas(lang, parts[1]) ? parts[1] : null;
  var key = lang.address + (pkg ? "/" + pkg : "");
  if (location.hash !== "#" + key) location.replace("#" + key);
  var page = (pkg ? SITE.game : SITE.menu).replace("{config}", SITE.configs[key]);
  document.write(page);
})();
"""
    out.append(("site/pages.js", ("/* Made by Edugame Kit: every page of the standalone copy. */\nwindow.EDUGAME_SITE = %s;\n"
                                  % json.dumps(data, ensure_ascii=False)).encode("utf-8")))
    out.append(("site/router.js", router.encode("utf-8")))
    index = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="site/pages.js"></script>
<script src="site/router.js"></script>
</head>
<body>
<noscript>%s needs JavaScript.</noscript>
</body>
</html>
""" % escape(project.title)
    out.append(("index.html", index.encode("utf-8")))
    out.append(("edugame.js", helper))
    whole = project.variant(None, languages)
    png = build.rachel_icon(whole)
    if png:
        files["rachel-icon.png"] = png
    elif whole.icon and whole.icon not in files:
        files[whole.icon] = build._read(whole, whole.icon)
    files["rachel-index.php"] = platforms.rachel_index(whole, "rachel-icon.png" if png else None, "index.html").encode("utf-8")
    readme = ("%s %s\n\nThe whole game, with its menu. Keep all these files together. Results are kept in the browser.\n\n"
              "On a computer: open index.html in a web browser. It works without the internet.\n"
              "On RACHEL: put these files in a folder of their own in the modules folder.\n"
              "In Kolibri or Moodle: use the zip of each part of the game instead, so its progress is saved.\n"
              % (project.title, project.version))
    out.append(("README.txt", readme.encode("utf-8")))
    out += sorted(files.items())
    return out


def standalone_zip(project, out_dir, languages=None, repo=None):
    """<game>-standalone-<version>.zip, the standalone copy of the site. Returns its path."""
    path = os.path.join(out_dir, standalone_name(project))
    return build._write_zip(path, standalone_entries(project, languages, repo))


# The names before 0.3.12 (a game's own tests may use them)
offline_name, offline_entries, offline_zip = standalone_name, standalone_entries, standalone_zip
