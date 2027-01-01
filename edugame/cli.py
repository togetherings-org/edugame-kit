"""
The edugame command.

    edugame new my-game [--type scored]   start a game from a template
    edugame check my-game                 find problems, and words still to translate
    edugame preview my-game               try it in the test page (pretend learning system)
    edugame build my-game                 dist/<name>-<version>.zip, the universal zip
    edugame build my-game --sugarizer --zim  (one ZIM file for the whole game)
    edugame release my-game -o release    every file a release gets (edugame.json's "release")
    edugame translate my-game fr          add a language to translate
    edugame pages my-game -o site         a GitHub Pages site for the game (with GoatCounter, if asked)
"""
import argparse
import functools
import datetime
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from . import __version__, build, pages, project as projects, repository

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def _load(folder):
    try:
        return projects.load(folder)
    except projects.ProjectError as e:
        print("%s can't be built yet:" % folder, file=sys.stderr)
        for p in e.problems:
            print("  - " + p, file=sys.stderr)
        sys.exit(1)


def cmd_new(args):
    if args.develop and not args.github:
        sys.exit("--develop adds to the GitHub files: use it with --github.")
    if os.path.exists(args.folder) and os.listdir(args.folder):
        sys.exit("%s already exists and isn't empty." % args.folder)
    shutil.copytree(os.path.join(TEMPLATES, args.type), args.folder, dirs_exist_ok=True)
    name = os.path.basename(os.path.abspath(args.folder))
    slug = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-") or "my-game"
    path = os.path.join(args.folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["id"] = args.id or "org.example." + slug
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    lang = os.path.join(args.folder, "lang", "en.json")
    with open(lang, encoding="utf-8") as f:
        words = json.load(f)
    words["title"] = args.title or name.replace("-", " ").replace("_", " ").strip().capitalize()
    with open(lang, "w", encoding="utf-8") as f:
        json.dump(words, f, indent=2, ensure_ascii=False)
        f.write("\n")
    _repository_files(args, words, data)
    from . import review
    game = projects.load(args.folder)
    review.make(game, os.path.join(args.folder, *projects.TRANSLATIONS.split("/")))
    if args.github:
        workflows = os.path.join(args.folder, ".github", "workflows")
        os.makedirs(workflows, exist_ok=True)
        # plans.yml only runs in Togetherings' own repositories (togetherings-org): elsewhere it does nothing.
        for name in ("pages.yml", "build.yml", "plans.yml"):
            shutil.copy(os.path.join(TEMPLATES, "github", name), os.path.join(workflows, name))
        shutil.copy(os.path.join(TEMPLATES, "github", "dependabot.yml"), os.path.join(args.folder, ".github", "dependabot.yml"))
        if args.develop:
            shutil.copy(os.path.join(TEMPLATES, "github", "quick.yml"), os.path.join(workflows, "quick.yml"))
    print("Made %s, a %s Game. Next:" % (args.folder, "Saved" if args.type == "saved" else "Scored"))
    print("  edugame preview %s    try it" % args.folder)
    print("  edugame build %s      make the zip" % args.folder)
    print("Change the id in edugame.json to one of your own before you share the game.")
    if args.github:
        print("On GitHub: make the folder a repository and push it. The Build workflow checks the game, makes the zips")
        print("(and attaches them to each release), and Dependabot opens a pull request when there's a new kit release.")
        print("Set up the repository once (README.md says the same):")
        for step in SETUP_STEPS + (DEVELOP_STEPS if args.develop else ()):
            print("  - " + step)
        print("  - Topics, so people find it on GitHub (with GitHub's gh tool, or the gear by About on the repository's page):")
        print("      gh repo edit --add-topic " + ",".join(TOPICS))
        print("    plus a few about what it teaches (Togetherings' own games also add faya-games).")
    if args.develop:
        print("Then make the develop branch (git switch -c develop, then git push -u origin develop): changes go there")
        print("first. Edugame Kit's docs/DEVELOP.md explains this way of working.")
    if not args.repo:
        print("README.md links to https://OWNER.github.io/REPOSITORY/: put in yours (or use --repo owner/name).")


# Topics every game made with the kit can use; README.md's setup list says the same.
TOPICS = ("educational-game", "edugame-kit", "kolibri", "moodle", "rachel", "scorm", "offline-first")

SETUP_STEPS = (
    "Settings > Pages > Source: GitHub Actions (the game's web page)",
    "Settings > General > Pull Requests: tick Automatically delete head branches",
    "Settings > Rules > Rulesets > New ruleset > Import a ruleset: protect-main.json from Edugame Kit's docs/rulesets",
)

# The extra steps for a game that works on a develop branch (--develop; docs/DEVELOP.md).
DEVELOP_STEPS = (
    "Settings > Rules > Rulesets > New ruleset > Import a ruleset: protect-develop.json from the same folder, so that"
    " merging develop into main doesn't delete it",
    "Settings > General > Pull Requests: keep Allow merge commits ticked (develop is merged into main with a merge commit)",
)


def _repository_files(args, words, data):
    """README.md, CHANGELOG.md, CLAUDE.md, ACCESSIBILITY.md, .gitignore and LICENSE (MIT, as edugame.json's "license" says) for the
    game's repository (templates/repo). The game's edugame.json keeps them out of its zips ("exclude")."""
    owner, _, repo = (args.repo or "OWNER/REPOSITORY").partition("/")
    ours = owner.lower() == repository.TOGETHERINGS
    fill = {
        "title": words["title"],
        "description": words.get("description", ""),
        "type": "Saved" if data.get("type") == "saved" else "Scored",
        "repo": repo,
        "site": "https://faya.games/%s/" % repo if ours else "https://%s.github.io/%s/" % (owner.lower(), repo),
        "releases": "https://github.com/%s/%s/releases/latest" % (owner, repo),
        "languages": ", ".join(_language_name(args.folder, code) for code in data.get("languages", ["en"])),
        "year": str(datetime.date.today().year),
        "authors": ", ".join(data.get("authors") or ["the authors"]),
    }
    src = os.path.join(TEMPLATES, "repo")
    develop, own = {}, {}
    if ours:
        with open(os.path.join(src, "togetherings.md"), encoding="utf-8") as f:
            own = _sections(f.read())
    if getattr(args, "develop", False):
        with open(os.path.join(src, "develop.md"), encoding="utf-8") as f:
            develop = _sections(f.read())
    for name, dest in (("README.md", "README.md"), ("CHANGELOG.md", "CHANGELOG.md"), ("CLAUDE.md", "CLAUDE.md"),
                       ("ACCESSIBILITY.md", "ACCESSIBILITY.md"), ("gitignore", ".gitignore"), ("LICENSE", "LICENSE"), ("changes.md", "changes/README.md")):
        with open(os.path.join(src, name), encoding="utf-8") as f:
            text = _togetherings(name, f.read(), own)
        for key, value in fill.items():
            text = text.replace("{{%s}}" % key, value)
        text = _develop(name, text, develop)
        os.makedirs(os.path.dirname(os.path.join(args.folder, dest)), exist_ok=True)
        with open(os.path.join(args.folder, dest), "w", encoding="utf-8") as f:
            f.write(text)


def _sections(text):
    """templates/repo/develop.md's parts: each starts with a line "<!-- name -->"."""
    parts, name = {}, None
    for line in text.splitlines(keepends=True):
        m = re.match(r"<!-- (\S+) -->\s*$", line)
        if m:
            name = m.group(1)
            parts[name] = ""
        elif name:
            parts[name] += line
    return {k: v.strip("\n") + "\n" for k, v in parts.items()}


def _togetherings(name, text, own):
    """In togetherings-org, the README and CLAUDE.md say what its own games need (templates/repo/togetherings.md)."""
    if not own:
        return text
    if name == "README.md":
        text = text.replace("({{releases}})\n", "({{releases}})" + own["readme-next"], 1)
        text = text.rstrip("\n") + "\n\n" + own["readme-end"]
    elif name == "CLAUDE.md":
        text = text.replace("- **The version changes only", own["claude"] + "- **The version changes only", 1)
    return text


def _develop(name, text, develop):
    """With --develop, the README and CLAUDE.md say how the develop branch works (templates/repo/develop.md)."""
    if not develop:
        return text
    if name == "README.md":
        text = text.replace("\n## Releasing\n", "\n" + develop["readme"] + "\n## Releasing\n", 1)
        text = text.replace("\n- **Topics**", "\n" + develop["readme-setup"] + "- **Topics**", 1)
    elif name == "CLAUDE.md":
        start = text.index("- **The version changes only")
        text = text[:start] + develop["claude"]
    return text


def _language_name(folder, code):
    try:
        with open(os.path.join(folder, "lang", code + ".json"), encoding="utf-8") as f:
            return json.load(f).get("_language", {}).get("name") or code
    except (OSError, ValueError):
        return code


def cmd_menu(args):
    """Add the starter menu (templates/menu) to a game with packages, and name it in edugame.json."""
    path = os.path.join(args.folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not data.get("packages"):
        sys.exit("A menu lists a game's packages: add packages to edugame.json first.")
    src = os.path.join(TEMPLATES, "menu")
    made = []
    for root, _dirs, files in os.walk(src):
        for name in files:
            rel = os.path.relpath(os.path.join(root, name), src)
            dest = os.path.join(args.folder, rel)
            if os.path.exists(dest):
                sys.exit("%s is already there: nothing was changed." % rel)
            made.append((os.path.join(root, name), dest, rel))
    for from_, dest, _rel in made:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy(from_, dest)
    pages_cfg = data.setdefault("pages", {})
    if "menu" not in pages_cfg:
        pages_cfg["menu"] = {"page": "menu.html", "files": ["menu/*"]}
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print("Added the menu: %s." % ", ".join(rel.replace(os.sep, "/") for _f, _d, rel in made))
    print("edugame.json's pages.menu names it. Try it: edugame pages %s -o site, then open site/index.html"
          % args.folder)
    print("through a web server (python -m http.server -d site).")


def cmd_check(args):
    p = _load(args.folder)
    print("%s %s: a %s Game in %s." % (p.title, p.version, p.type.capitalize(), ", ".join(p.languages)))
    for pkg in p.packages():
        v = p.variant(pkg["id"])
        print("  package %s: %s (%d files, %s)" % (pkg["id"], v.title, len(v.files()), ", ".join(v.languages)))
    for code, keys in sorted(projects.missing_strings(p).items()):
        print("  lang/%s.json is missing %d words: %s" % (code, len(keys), ", ".join(keys[:8]) + (" ..." if len(keys) > 8 else "")))
    for key, files in sorted(projects.unknown_keys(p).items()):
        print("  %s uses the word '%s', which lang/%s.json doesn't have" % (", ".join(files[:3]), key, p.language))
    from . import contrast, review
    _check_translations(p)
    for code, note in review.drafts(p):
        print("  note: lang/%s.json is a draft (learners don't see this; edugame review --drafts makes its spreadsheet)."
              % code)
    notes = contrast.check_project(p)
    if notes:
        print("  note: colours that may be hard to see (text needs 4.5:1, things to press 3:1 against the page):")
        for theme, sel, what, r, need in notes[:12]:
            print("        %s theme, %s: %s is %.1f:1" % (theme, sel, what, r))
        if len(notes) > 12:
            print("        ... and %d more" % (len(notes) - 12))
        print("        It reads the CSS files only: check colours drawn in SVG or set by script by hand, in both themes.")
    from . import icons
    for note in icons.check(p):
        print("  note: " + note)
    for code, keys in sorted(projects.title_case_words(p).items()):
        print("  note: lang/%s.json has words in Title Case, where players see sentence case (\"Play again\"): %s"
              % (code, ", ".join(keys[:8]) + (" ..." if len(keys) > 8 else "")))
        print("        Names keep their capitals: list them in \"_names\" (docs/LANGUAGES.md, \"Names\").")
    for code, found in sorted(projects.unagreed_names(p).items()):
        print("  note: lang/%s.json doesn't use the agreed name for: %s" % (code, ", ".join(
            "%s in %s (%s)" % (term, key, name) for key, term, name in found[:6]) + (" ..." if len(found) > 6 else "")))
        print("        Use the agreed name, or give this language's name in its \"_names\".")
    for note in repository.check(p):
        print("  note: " + note)
    print("No problems found.")


def _check_translations(p):
    """Every language has an up-to-date spreadsheet for translators in the repository (docs/LANGUAGES.md). A note, and
    in GitHub's checks a warning on the pull request too."""
    from . import review
    if not repository.root(p.folder):
        return                      # not a repository: like the kit's own examples
    missing, old = review.standing(p)
    says = []
    if missing:
        says.append("no spreadsheet for translators for %s" % ", ".join(missing))
    if old:
        says.append("the spreadsheet for translators is out of date for %s" % ", ".join(old))
    if says:
        text = "%s. Run: edugame review %s, and save docs/translations/ with the game." % ("; ".join(says), p.folder)
        print("  TRANSLATIONS: " + text)
        print("        Every language a game supports needs one (docs/LANGUAGES.md, \"The standard for every game\").")
        if os.environ.get("GITHUB_ACTIONS"):
            print("::warning title=Spreadsheets for translators::" + text)


def _languages(args):
    return [c.strip() for c in args.lang.split(",") if c.strip()] if getattr(args, "lang", None) else None


def cmd_build(args):
    p = _load(args.folder)
    zim = args.zim or args.all
    if zim:
        try:
            import libzim.writer  # noqa: F401
        except ImportError:
            msg = "Making a ZIM file needs libzim: pip install libzim"
            if args.zim:
                sys.exit(msg)
            print(msg + " (skipped)", file=sys.stderr)
            zim = False
    try:
        made = build.build_all(p, args.out_dir, package=args.package, languages=_languages(args),
                               each_language=args.each_language, sugarizer=args.sugarizer or args.all,
                               sugar_lib=args.sugar_lib, zim=zim)
    except (projects.ProjectError, ValueError) as e:
        sys.exit(str(e))
    for path in made:
        print("Made %s (%d KB)" % (path, (os.path.getsize(path) + 1023) // 1024))


def cmd_bundle(args):
    p = _load(args.folder)
    if not p.packages():
        print("%s has no packages: its zip is the whole game, so there's nothing to bundle." % p.title, file=sys.stderr)
    try:
        made = build.build_bundles(p, args.out_dir, languages=_languages(args))
        if p.menu and p.packages():
            made.append(pages.standalone_zip(p, args.out_dir, languages=_languages(args), repo=args.repo))
    except (projects.ProjectError, ValueError) as e:
        sys.exit(str(e))
    for path in made:
        print("Made %s (%d KB)" % (path, (os.path.getsize(path) + 1023) // 1024))


def cmd_release(args):
    p = _load(args.folder)
    try:
        made = build.build_release(p, args.out_dir, repo=args.repo, bundles=args.bundles, each_language=args.each_language)
    except ImportError:
        sys.exit("This release has a ZIM file (edugame.json's \"release\"), which needs libzim: pip install libzim. "
                 'Or leave "zim" out of "release": {"files": [...]}.')
    except (projects.ProjectError, ValueError) as e:
        sys.exit(str(e))
    for path in made:
        print("Made %s (%d KB)" % (path, (os.path.getsize(path) + 1023) // 1024))


def cmd_pages(args):
    p = _load(args.folder)
    try:
        code = pages.build_pages(p, args.out_dir, args.goatcounter, args.repo, events=not args.no_events)
    except ValueError as e:
        sys.exit(str(e))
    print("Made the site in %s%s" % (args.out_dir, " (counted with GoatCounter: %s)" % code if code else " (no counting)"))


def cmd_translate(args):
    p = _load(args.folder)
    code = args.language
    if not projects.LANG_RE.match(code):
        sys.exit("Use a language code like fr or pt-BR.")
    path = os.path.join(p.folder, "lang", code + ".json")
    words = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            words = json.load(f)
    elif code.split("-")[0] != p.language.split("-")[0]:
        from . import review
        words["_draft"] = review.NEW_DRAFT      # until a fluent speaker has checked it (never shown to players)
    if "_language" not in words:
        rtl = code.split("-")[0].lower() in ("ar", "fa", "he", "ps", "ur", "yi", "dv", "ckb")
        words["_language"] = {"name": code, "dir": "rtl" if rtl else "ltr"}  # write the name in the language itself
    # The default language's words, to be translated (its notes for translators stay in its own file).
    added = [k for k in p.strings[p.language] if k not in words and k != "_notes"]
    for k in added:
        words[k] = p.strings[p.language][k]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(words, f, indent=2, ensure_ascii=False)
        f.write("\n")
    if code not in p.languages:
        p.data["languages"] = p.languages + [code]
        with open(os.path.join(p.folder, "edugame.json"), "w", encoding="utf-8") as f:
            json.dump(p.data, f, indent=2, ensure_ascii=False)
            f.write("\n")
    print("lang/%s.json has %d words to translate (copied from %s). Put the language's own name in _language."
          % (code, len(added), p.language))
    print("It's marked as a draft (\"_draft\"), which players never see: take that out once a fluent speaker has checked it.")
    print("When it's translated, run edugame review %s: it makes the spreadsheet for translators to check." % args.folder)
    if p.content_dirs:
        print("Content folders (%s) may need lang/%s.json files or editions too: see docs/LANGUAGES.md."
              % (", ".join(p.content_dirs), code))


def _signature(folder):
    """Changes whenever a file in the game folder changes."""
    sig = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in projects.SKIP_NAMES]
        for n in names:
            try:
                st = os.stat(os.path.join(root, n))
                sig.append((root, n, st.st_mtime_ns, st.st_size))
            except OSError:
                pass
    return hash(tuple(sorted(sig)))


class _PreviewHandler(SimpleHTTPRequestHandler):
    """Serves the test page at /test/, the game at /game/ and its screens page at /screens/, rebuilt when its files change."""

    folder = None
    state = None  # {"built": folder, "sig": signature, "lock": Lock, "old": [folders]}

    @property
    def built(self):
        return self.state["built"]

    def rebuild(self):
        """Build into a new folder and switch to it, so requests already running still find their files."""
        with self.state["lock"]:
            sig = _signature(self.folder)
            if sig == self.state["sig"]:
                return
            target = tempfile.mkdtemp(prefix="edugame-preview-")
            build.build_folder(_preview_project(self.folder, self.state["package"], self.state["languages"]), target)
            self.state["screens"] = None
            self.state["old"].append(self.state["built"])
            self.state["built"], self.state["sig"] = target, sig
            while len(self.state["old"]) > 2:
                shutil.rmtree(self.state["old"].pop(0), ignore_errors=True)

    def translate_path(self, path):
        path = urllib.parse.unquote(path.split("?", 1)[0])     # names with accents or spaces come %-encoded
        if path.startswith("/test/"):
            return os.path.join(build.RUNTIME, "test.html")
        if path.startswith("/game/"):
            rel = path[len("/game/"):] or "index.html"
            return os.path.join(self.built, *[x for x in rel.split("/") if x not in ("", "..")])
        if path.startswith("/screens/"):
            rel = path[len("/screens/"):] or "index.html"
            return os.path.join(self.screens(), *[x for x in rel.split("/") if x not in ("", "..")])
        return os.path.join(build.RUNTIME, "missing")

    def screens(self):
        """The screens page (screens.py), made the first time it's opened after a change, beside the built game."""
        from . import screens
        with self.state["lock"]:
            if not self.state.get("screens"):
                folder = os.path.join(self.state["built"], "edugame-screens-page")
                screens.make(projects.load(self.folder), folder, self.state["package"])
                self.state["screens"] = folder
            return self.state["screens"]

    def do_GET(self):
        if self.path in ("/", ""):
            p = _preview_project(self.folder, self.state["package"], self.state["languages"])
            self.send_response(302)
            self.send_header("Location", "/test/?game=/game/%s&id=%s&languages=%s" % (p.entry, p.id, ",".join(p.languages)))
            self.end_headers()
            return
        if self.path.split("?")[0].endswith(".html") and self.path.startswith("/game/") or self.path.split("?")[0] == "/screens/":
            try:
                self.rebuild()
            except projects.ProjectError as e:
                body = ("<h1>The game has problems</h1><ul>%s</ul>" % "".join("<li>%s</li>" % x for x in e.problems)).encode()
                self.send_response(500)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
                return
        SimpleHTTPRequestHandler.do_GET(self)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        SimpleHTTPRequestHandler.end_headers(self)

    def log_message(self, *a):
        pass


def _preview_project(folder, package=None, languages=None):
    p = projects.load(folder)
    if package is None and p.packages():
        package = p.packages()[0]["id"]
    return p.variant(package, languages) if (package or languages) else p


class _QuietServer(ThreadingHTTPServer):
    """The preview server, without a traceback each time a browser closes a connection early."""
    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (BrokenPipeError, ConnectionResetError)):
            ThreadingHTTPServer.handle_error(self, request, client_address)


def make_preview_server(folder, port, package=None, languages=None):
    folder = os.path.abspath(folder)
    built = tempfile.mkdtemp(prefix="edugame-preview-")
    build.build_folder(_preview_project(folder, package, languages), built)
    state = {"built": built, "sig": _signature(folder), "lock": threading.Lock(), "old": [],
             "package": package, "languages": languages}
    handler = type("Handler", (_PreviewHandler,), {"folder": folder, "state": state})
    return _QuietServer(("127.0.0.1", port), handler)


def cmd_kolibri_test(args):
    from . import kolibri_test
    sys.exit(kolibri_test.run(args.folder, play_file=args.play, port=args.port,
                              shots=args.screenshots, keep=args.keep, package=args.package,
                              packages=args.packages, only_changed=args.only_changed, part=args.part))


def cmd_games_page_test(args):
    from . import games_page_test
    sys.exit(games_page_test.run(args.folder, play_file=args.play, package=args.package, shots=args.screenshots))


def cmd_review(args):
    from . import review
    try:
        p = projects.load(args.folder)
    except projects.ProjectError as e:
        sys.exit("%s:\n  - %s" % (args.folder, "\n  - ".join(e.problems)))
    if args.apply:
        total = 0
        for path in args.apply:
            try:
                done, problems = review.apply(p, path)
            except (OSError, ValueError) as e:
                sys.exit(str(e))
            total += len(done)
            for rel, key, old, new in done:
                print("  %s %s: %r -> %r" % (rel, key, old, new))
            for why in problems:
                print("  not changed: " + why)
            print("%s: %d change(s) put in, %d row(s) left as they were." % (path, len(done), len(problems)))
        if total:
            print("Run edugame review again to bring the spreadsheets up to date.")
        return
    only = [c.strip() for c in args.languages.split(",")] if args.languages else None
    out = args.out or review.place(p)
    changed = review.make(p, out, only, args.drafts, check=args.check)
    if args.check:
        if changed:
            sys.exit("Out of date: %s. Run: edugame review %s" % (", ".join(changed), args.folder))
        print("The review spreadsheets are up to date.")
        return
    codes = review.languages_to_review(p, only, args.drafts)
    print("%d spreadsheet(s) in %s (%s); %d changed." % (len(codes), out, ", ".join(codes) or "none", len(changed)))


def cmd_fonts(args):
    from . import fonts
    try:
        p = projects.load(args.folder, making_font=bool(args.title))
    except projects.ProjectError as e:
        sys.exit("%s:\n  - %s" % (args.folder, "\n  - ".join(e.problems)))
    if args.check:
        problems = fonts.check(p, args.out)
        for name, chars in problems:
            print("  fonts/%s.woff2 was made before the text had: %s" % (name, " ".join(chars[:40])))
        if problems:
            sys.exit("Make them again: edugame fonts %s --font ... (as fonts/fonts.json lists)" % args.folder)
        print("The fonts have every character the text uses.")
        return
    if not args.font and not args.title:
        sys.exit("Name a font: edugame fonts %s --font NotoSansJP-Regular.otf --languages ja (or --title, for the bold look)" % args.folder)
    try:
        import fontTools  # noqa: F401
    except ImportError:
        sys.exit("This needs fontTools: pip install fonttools brotli")
    if args.title:
        path, added, lacks = fonts.make_title(p, args.title, args.family, args.name or "title", args.text or (), args.out)
        rel = os.path.relpath(path, p.folder).replace(os.sep, "/")
        with open(os.path.join(p.folder, args.out, "fonts.json"), encoding="utf-8") as f:
            family = json.load(f)[args.name or "title"]["title"]
        print("%s: %.1f KB." % (rel, os.path.getsize(path) / 1024.0))
        if added:
            print("  letters put together from the font's own: " + " ".join(added))
        if lacks:
            print("  letters it doesn't have (the device's own font shows them): " + " ".join(lacks[:60]))
        print('In edugame.json: "look": {"style": "bold", "title_font": {"file": "%s", "family": "%s"}}' % (rel, family))
        print("Put the font's licence (OFL.txt) in fonts/, and credit it.")
        return
    langs = [c.strip() for c in args.languages.split(",")] if args.languages else None
    for path in args.font:
        written, chars, lacks = fonts.make(p, path, args.name if len(args.font) == 1 else None, langs, args.text or (), args.out)
        if not written:
            print("%s: has none of the characters the text uses." % path)
            continue
        print("%s: %d characters, %.1f KB." % (written, len(chars), os.path.getsize(written) / 1024.0))
        if lacks and args.verbose:
            print("  not in this font (other fonts or the device's own): " + " ".join(lacks[:60]))
    print("Link fonts/fonts.css from index.html, and put the font's licence (OFL.txt) in fonts/.")


def cmd_icons(args):
    from . import icons
    p = _load(args.folder)
    notes = icons.check(p)
    for note in notes:
        print("  note: " + note)
    if args.check:
        if notes:
            sys.exit("The icon doesn't follow docs/ICONS.md yet (notes above).")
        print("The icon follows docs/ICONS.md.")
        return
    written, pngs = icons.make(p, args.out_dir, pngs=not args.svg_only)
    for path in written:
        print(path)
    if args.zip:
        print("Made " + icons.write_zip(p, written, args.zip))
    if not pngs and not args.svg_only:
        print("Only SVG files: PNG files need rsvg-convert (librsvg: apt install librsvg2-bin, brew install librsvg).")


def cmd_changes(args):
    """Prints game=true or game=false: whether a change reaches learners (for GitHub's GITHUB_OUTPUT)."""
    from . import changes
    paths = changes.read_list(args.files)
    patterns = args.skip_for.split() if args.skip_for is not None else list(changes.DOCS)
    docs = bool(patterns) and changes.docs_only(paths, patterns)
    print("game=%s" % ("false" if docs else "true"))
    print("%d file(s) changed: %s" % (len(paths), "documents only, so the game's slow checks are skipped" if docs
                                      else "the game's checks all run"), file=sys.stderr)


def _release_of(args):
    """What to release: a game (its edugame.json says its name and version), or anything else with --name and --set-version."""
    from . import notes
    if getattr(args, "set_version", None):
        return notes.root(args.folder), args.set_version, getattr(args, "name", None) or "Version"
    p = _load(args.folder)
    return notes.root(p.folder), p.version, getattr(args, "name", None) or p.title


def cmd_release_notes(args):
    from . import notes
    top, version, _ = _release_of(args)
    for x in notes.problems(top):
        print(x, file=sys.stderr)
    print(notes.release_notes(top, version) or "There are no notes for %s yet." % version)


def cmd_draft_release(args):
    from . import notes
    top, version, name = _release_of(args)
    print(notes.draft(top, version, name, args.repo, args.branch))


def cmd_next_version(args):
    from . import notes
    if not notes.VERSION.match(args.version):
        sys.exit("Give the new version like 0.7.0")
    p = _load(args.folder)
    if args.version == p.version:
        sys.exit("It's already %s." % p.version)
    top = notes.root(p.folder)
    n = notes.fold(top, p.version)
    path = os.path.join(p.folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    text, found = re.subn(r'("version"\s*:\s*")%s(")' % re.escape(p.version), r"\g<1>%s\g<2>" % args.version, text, count=1)
    if not found:
        sys.exit("Couldn't find the version in edugame.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("%s is now %s. %s" % (p.title, args.version, "%d change note(s) joined into CHANGELOG.md, under %s." % (n, p.version) if n
                                else "There were no change notes to join."))


def cmd_screens(args):
    from . import screens
    p = _load(args.folder)
    sys.exit(screens.run(p, out=args.out, do_check=args.check, shots=args.screenshots, port=args.port, package=args.package,
                         browser=not args.no_browser, long_words=args.long_words))


def cmd_preview(args):
    _load(args.folder)
    try:
        server = make_preview_server(args.folder, args.port, args.package, _languages(args))
    except projects.ProjectError as e:
        sys.exit(str(e))
    url = "http://127.0.0.1:%d/" % server.server_address[1]
    print("Test page: %s  (press Ctrl+C to stop; reload the page after you change the game)" % url)
    if not args.no_browser:
        threading.Timer(0.5, functools.partial(webbrowser.open, url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def main(argv=None):
    parser = argparse.ArgumentParser(prog="edugame", description="Make games that save everywhere: Kolibri, Moodle, RACHEL, Sugarizer and Kiwix.")
    parser.add_argument("--version", action="version", version="Edugame Kit %s" % __version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("new", help="start a game from a template")
    p.add_argument("folder")
    p.add_argument("--type", choices=("saved", "scored"), default="saved", help="Saved Games keep progress; Scored Games also keep a score")
    p.add_argument("--id", help="the game's id, like org.example.my-game")
    p.add_argument("--title")
    p.add_argument("--github", action="store_true", help="also add workflows that build the zips and publish the game to GitHub Pages")
    p.add_argument("--repo", help="the game's repository on GitHub, like owner/name: README.md links to its page and releases")
    p.add_argument("--develop", action="store_true", help="with --github: work on a develop branch, with quick checks on each push"
                   " and a pull request into main for each update (docs/DEVELOP.md)")
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("check", help="find problems and missing translations")
    p.add_argument("folder")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("build", help="make the zip (and the Sugarizer and Kiwix files)")
    p.add_argument("folder")
    p.add_argument("-o", "--out-dir", default="dist")
    p.add_argument("--sugarizer", action="store_true", help="also make a Sugarizer activity")
    p.add_argument("--sugar-lib", help="the lib folder of a Sugarizer activity, to save in the Journal")
    p.add_argument("--zim", action="store_true", help="also make a ZIM file for Kiwix (needs libzim)")
    p.add_argument("--all", action="store_true", help="make everything this computer can")
    p.add_argument("--package", help="only this package (see packages in edugame.json)")
    p.add_argument("--lang", help="only these languages, like fr or fr,en (the first is the default)")
    p.add_argument("--each-language", action="store_true", help="one zip per language, instead of one with every language")
    p.set_defaults(func=cmd_build)

    p = sub.add_parser("bundle", help="for a game with packages: a zip of every package's zip, one for each language "
                                      "and, with a menu page, the standalone copy of the site")
    p.add_argument("folder")
    p.add_argument("-o", "--out-dir", default="bundles")
    p.add_argument("--lang", help="only these languages, like fr or fr,en")
    p.add_argument("--repo", help="owner/name on GitHub: the standalone copy's menu links to the latest release")
    p.set_defaults(func=cmd_bundle)

    p = sub.add_parser("release", help="every file a published release gets, as edugame.json's \"release\" says: the game, "
                                       "a file for each language, the icons zip, and one ZIM file for the whole game")
    p.add_argument("folder")
    p.add_argument("-o", "--out-dir", default="release")
    p.add_argument("--repo", help="owner/name on GitHub: the standalone copy's menu links to the latest release")
    p.add_argument("--bundles", action="store_true", help="game.yml's old release-bundles: changes nothing now "
                                                          "(a game with packages always gets bundles)")
    p.add_argument("--each-language", action="store_true", help='also a file for each language, even if edugame.json\'s '
                                                                '"release" leaves "languages" out')
    p.set_defaults(func=cmd_release)

    p = sub.add_parser("menu", help="for a game with packages: add a starter menu page for its website (pages.menu)")
    p.add_argument("folder")
    p.set_defaults(func=cmd_menu)

    p = sub.add_parser("preview", help="try the game in the test page")
    p.add_argument("folder")
    p.add_argument("--port", type=int, default=8100)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--package", help="the package to try (the first, if the game has packages)")
    p.add_argument("--lang", help="only these languages, like fr or fr,en")
    p.set_defaults(func=cmd_preview)

    p = sub.add_parser("release-notes", help="print the next release's notes, from changes/ and CHANGELOG.md (docs/RELEASING.md)")
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--set-version", metavar="X.Y.Z", help="the version, for something that isn't a game")
    p.set_defaults(func=cmd_release_notes)

    p = sub.add_parser("draft-release", help="make or update the draft of the next release on GitHub (the workflow runs it)")
    p.add_argument("folder", nargs="?", default=".")
    p.add_argument("--repo", required=True, metavar="OWNER/REPOSITORY")
    p.add_argument("--branch", default="main", help="the branch the release is made from (default: main)")
    p.add_argument("--name", help="its name in the release's title (default: the game's)")
    p.add_argument("--set-version", metavar="X.Y.Z", help="the version, for something that isn't a game")
    p.set_defaults(func=cmd_draft_release)

    p = sub.add_parser("next-version", help="after a release: join its change notes into CHANGELOG.md, and change the game's version")
    p.add_argument("version", metavar="X.Y.Z")
    p.add_argument("folder", nargs="?", default=".")
    p.set_defaults(func=cmd_next_version)

    p = sub.add_parser("screens", help="every screen of the game, each one button away, in each theme, language, and size")
    p.add_argument("folder")
    p.add_argument("-o", "--out", help="put the page in this folder, to share, instead of opening it")
    p.add_argument("--check", action="store_true", help="open every screen at every size, and fail if one doesn't fit or has an "
                                                        "error (needs playwright)")
    p.add_argument("--long-words", action="store_true", help="with --check: make every word about 40%% longer, to find text that "
                                                             "won't fit in some languages")
    p.add_argument("--screenshots", help="with --check: a folder for a picture of each screen")
    p.add_argument("--package", help="only this package (default: pages.screens.packages, or the first)")
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--no-browser", action="store_true", help="don't open a browser")
    p.set_defaults(func=cmd_screens)

    p = sub.add_parser("pages", help="make a GitHub Pages site: the game (a full-screen game: a front page too)")
    p.add_argument("folder")
    p.add_argument("-o", "--out-dir", default="site")
    p.add_argument("--goatcounter", help="count visits with this GoatCounter code (or set GOATCOUNTER_CODE)")
    p.add_argument("--repo", help="owner/name on GitHub, to link the latest release")
    p.add_argument("--no-events", action="store_true", help="count page views only, not rounds")
    p.set_defaults(func=cmd_pages)

    p = sub.add_parser("translate", help="add a language (or the words it's missing)")
    p.add_argument("folder")
    p.add_argument("language")
    p.set_defaults(func=cmd_translate)

    p = sub.add_parser("kolibri-test", help="play the game in a real Kolibri, as a learner (needs kolibri and playwright)")
    p.add_argument("folder")
    p.add_argument("--play", help="the game's play steps (default: tests/kolibri_play.py in the folder)")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--screenshots", default="kolibri-screenshots", help="folder for screenshots ('' for none)")
    p.add_argument("--keep", action="store_true", help="keep the throwaway Kolibri's files, to look at afterwards")
    p.add_argument("--packages", default="all",
                   help='for a game with packages: how many to play, from the first ("all", the default, or a number)')
    p.add_argument("--package", help="play only this package")
    p.add_argument("--only-changed", metavar="FILE",
                   help="a list of changed files (git diff --name-only): play only the packages whose own files "
                        "changed, or as usual when the change is shared by every package")
    p.add_argument("--part", help='play one part of the packages, like 2/3 (for parallel jobs)')
    p.set_defaults(func=cmd_kolibri_test)

    p = sub.add_parser("games-page-test", help="play the game on the Edugame Hub games page, with the same play "
                                               "steps (needs edugame-hub and playwright)")
    p.add_argument("folder")
    p.add_argument("--play", help="the game's play steps (default: tests/kolibri_play.py in the folder)")
    p.add_argument("--package", help="the package to play (default: the first, for a game with packages)")
    p.add_argument("--screenshots", default="games-page-screenshots", help="folder for screenshots ('' for none)")
    p.set_defaults(func=cmd_games_page_test)

    p = sub.add_parser("review", help="spreadsheets for a language expert to review each language, and --apply to put "
                                      "their changes back (docs/LANGUAGES.md)")
    p.add_argument("folder")
    p.add_argument("--languages", help="only these languages, like es,pt (default: all but the default language)")
    p.add_argument("--drafts", action="store_true", help='only draft languages (lang files with "_draft")')
    p.add_argument("-o", "--out", help="the folder for the spreadsheets (default: docs/translations in the game)")
    p.add_argument("--check", action="store_true", help="only check they're up to date (for the Build workflow)")
    p.add_argument("--apply", nargs="+", metavar="CSV", help="put a returned spreadsheet's changes into the language files")
    p.set_defaults(func=cmd_review)

    p = sub.add_parser("fonts", help="small fonts for the scripts a game shows, cut to the characters its text uses "
                                     "(needs fonttools)")
    p.add_argument("folder")
    p.add_argument("--font", nargs="+", help="font files (.otf, .ttf) to cut")
    p.add_argument("--languages", help="only the text in these languages, like ja (default: every language)")
    p.add_argument("--title", metavar="FONT", help="make the bold look's title font from this one (docs/LOOK.md)")
    p.add_argument("--family", help='with --title: what to call it, like "My game title" (default: the game\'s name and "title")')
    p.add_argument("--name", help="the file's name in fonts/ (default: the language, or the font's name; \"title\" with --title)")
    p.add_argument("--text", nargs="+", metavar="PATTERN", help="more files whose text counts, like 'maps/*/settings.js'")
    p.add_argument("-o", "--out", default="fonts", help="the folder in the game (default: fonts)")
    p.add_argument("--check", action="store_true", help="fail when the text has characters made since the fonts were")
    p.add_argument("-v", "--verbose", action="store_true", help="also list the characters the font doesn't have")
    p.set_defaults(func=cmd_fonts)

    p = sub.add_parser("icons", help="check the icon against docs/ICONS.md, and make its sizes and shapes (PNGs need "
                                     "rsvg-convert)")
    p.add_argument("folder")
    p.add_argument("-o", "--out-dir", default="dist/icons")
    p.add_argument("--check", action="store_true", help="only check the icon; fail when it doesn't follow docs/ICONS.md")
    p.add_argument("--svg-only", action="store_true", help="only the SVG shapes, without PNG files")
    p.add_argument("--zip", metavar="DIR", help="also put them in one zip in DIR (<game>-<version>-icons.zip), for a release")
    p.set_defaults(func=cmd_icons)

    p = sub.add_parser("changes", help="for workflows: whether a change reaches learners (prints game=true or false)")
    p.add_argument("--files", required=True, help="a list of changed files, one per line (git diff --name-only)")
    p.add_argument("--skip-for", help="patterns of files that never reach learners, separated by spaces "
                                      "(default: *.md docs/* LICENSE ...); \"\" to never skip")
    p.set_defaults(func=cmd_changes)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
