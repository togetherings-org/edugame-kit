"""
Building a game folder into files for each platform.

* build_zip: the universal zip. The same file works as a Kolibri HTML5 app
  (channels and the Edugame Hub games page), a SCORM 1.2 package (Moodle and
  other learning systems) and, unzipped, a RACHEL module or a website.
* build_sugarizer: a zip holding <Name>.activity/, for Sugarizer.
* build_zim: a ZIM file for Kiwix (needs the libzim package); game_zim, one for the whole game.
* build_release: every file a published release gets (edugame.json's "release").
* build_folder: the game with its generated files, unzipped (used by the test page).
* build_all: everything the command line asks for, for every package and language.

Content JSON and HTML pages (in the folders edugame.json lists under "content")
go into the zips as small scripts, file.json.js and file.html.js, so the save
helper can load them when they're needed, even from a folder (see EduGame.load
in runtime/edugame.js).
"""
import json
import os
import re
import shutil
import time
import zipfile

from . import __version__, look, platforms, textfonts

RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")
#: Same date for every file, so building the same game twice gives the same zip.
ZIP_DATE = (2020, 1, 1, 0, 0, 0)


def helper_js(project=None, menu=False):
    """edugame.js for a game: the helper, and for a game that chooses them, the bold look (look.py) and fonts (textfonts.py). menu: the website's, with the
    look of its menu page too."""
    with open(os.path.join(RUNTIME, "edugame.js"), encoding="utf-8") as f:
        text = f.read()
    return text + look.script(project, menu) + textfonts.script(project) if project else text


def config_js(project, **extra):
    cfg = project.config()
    cfg.update(extra)
    return ("/* Made by Edugame Kit %s from edugame.json and lang/. Don't edit: run edugame build. */\n"
            "window.EDUGAME_CONFIG = %s;\n" % (__version__, json.dumps(cfg, ensure_ascii=False, sort_keys=True)))


def rachel_icon(project):
    """The icon as a 128-pixel PNG for RACHEL's home page, or None (no SVG icon, or no rsvg-convert)."""
    if not project.icon or not project.icon.endswith(".svg"):
        return None
    from . import icons
    return icons.png_bytes(_read(project, project.icon), 128)


def generated(project, **extra):
    """{path: text (or bytes, for pictures)} for the files every build adds."""
    files = project.files()
    png = rachel_icon(project)
    out = {
        "edugame.js": helper_js(project, menu=bool(project.menu and "site" in extra)),
        "edugame-config.js": config_js(project, **extra),
        "edugame-hub.json": json.dumps(project.hub_manifest(), indent=2, ensure_ascii=False) + "\n",
        "rachel-index.php": platforms.rachel_index(project, "rachel-icon.png" if png else None),
    }
    if png:
        out["rachel-icon.png"] = png
    out.update(textfonts.files(project))
    listed = sorted(set(files) | set(out) | {"imsmanifest.xml"})
    out["imsmanifest.xml"] = platforms.scorm_manifest(project, listed)
    return out


#: Visit counting belongs to the game's website alone (pages.py): no release file may carry it, not even hidden.
COUNTING = re.compile(rb"goatcounter|gc\.zgo\.at", re.IGNORECASE)


def check_no_counting(entries, what="This build"):
    """Raises ValueError if any file in ``entries`` ([(name, bytes)]) has visit counting in it (GoatCounter's code or
    address), which only the website may have. Every zip, the standalone copy and the ZIM file go through here."""
    found = [name for name, data in entries if COUNTING.search(data)]
    if found:
        raise ValueError("%s would carry visit counting (GoatCounter), which only the game's website may have: %s. "
                         "Take it out of the game's own files." % (what, ", ".join(found[:5])))


def _write_zip(path, entries):
    """entries: [(name in zip, bytes)]. Never with visit counting in them (check_no_counting)."""
    check_no_counting(entries, os.path.basename(path))
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries:
            info = zipfile.ZipInfo(name, ZIP_DATE)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    os.replace(tmp, path)
    return path


def _read(project, rel):
    with open(os.path.join(project.folder, rel), "rb") as f:
        return f.read()


def content_script(rel, data):
    """A content file as a script the save helper loads (EduGame.load): JSON as its data, an HTML page as its text."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as e:
        raise ValueError("%s isn't UTF-8: %s" % (rel, e))
    if rel.endswith(".html"):
        value = text
    else:
        try:
            value = json.loads(text)
        except ValueError as e:
            raise ValueError("%s isn't valid JSON: %s" % (rel, e))
    return ("/* Made by Edugame Kit from %s. Edit that file, not this one. */\n"
            "EduGame._content(%s, %s);\n" % (rel, json.dumps(rel), json.dumps(value, ensure_ascii=False, separators=(",", ":"))))


def entries(project, **extra):
    out = []
    for rel in project.files():
        data = _read(project, rel)
        if project.is_content(rel):
            out.append((rel + ".js", content_script(rel, data).encode("utf-8")))
        else:
            out.append((rel, data))
    out += [(name, text if isinstance(text, bytes) else text.encode("utf-8"))
            for name, text in sorted(generated(project, **extra).items())]
    return out


def file_name(project, ext=".zip", suffix=""):
    """<game>[-<package>][-<language>]-<version><suffix><ext>, for the zips of one build."""
    parts = [project.slug]
    if project.package:
        parts.append(project.package["id"])
    if getattr(project, "one_language", False):
        parts.append(project.language)
    return "-".join(parts) + "-" + project.version + suffix + ext


def build_zip(project, out_dir):
    path = os.path.join(out_dir, file_name(project))
    return _write_zip(path, entries(project))


def build_folder(project, target):
    """Write the game and its generated files into target (emptied first)."""
    if os.path.isdir(target):
        shutil.rmtree(target)
    for name, data in entries(project):
        path = os.path.join(target, *name.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    return target


SUGAR_LOADER = ('<script src="lib/require.js"></script>\n'
                '<script>requirejs.config({ baseUrl: "lib" });</script>\n')


def build_sugarizer(project, out_dir, sugar_lib=None):
    """A zip with <Name>.activity/ inside, to unzip into Sugarizer's activities folder.

    sugar_lib: the lib folder of any Sugarizer activity (with require.js and
    sugar-web/). With it, saves go to Sugarizer's Journal; without it they're
    kept in the browser.
    """
    folder = platforms.activity_folder_name(project) + ".activity"
    items = entries(project, sugarizer=bool(sugar_lib))
    out = []
    for name, data in items:
        if name in ("imsmanifest.xml", "rachel-index.php", "rachel-icon.png"):
            continue
        if name == project.entry and sugar_lib:
            # Load sugar-web's loader before the helper, so edugame.js can find it.
            page = data.decode("utf-8")
            page = re.sub(r'(<script[^>]*src="edugame-config\.js")', SUGAR_LOADER.replace("\\", "\\\\") + r"\1", page, count=1)
            data = page.encode("utf-8")
        out.append((folder + "/" + name, data))
    icon = None
    if project.icon and project.icon.endswith(".svg"):
        icon = _read(project, project.icon)
    out.append((folder + "/activity/activity-icon.svg", icon or platforms.plain_icon_svg(project).encode("utf-8")))
    out.append((folder + "/activity/activity.info", platforms.activity_info(project).encode("utf-8")))
    if sugar_lib:
        if not os.path.isfile(os.path.join(sugar_lib, "require.js")) or not os.path.isdir(os.path.join(sugar_lib, "sugar-web")):
            raise ValueError("%s needs require.js and a sugar-web folder (copy the lib folder of any Sugarizer activity)." % sugar_lib)
        for root, dirs, names in os.walk(sugar_lib):
            dirs.sort()
            for n in sorted(names):
                full = os.path.join(root, n)
                rel = os.path.relpath(full, sugar_lib).replace(os.sep, "/")
                with open(full, "rb") as f:
                    out.append((folder + "/lib/" + rel, f.read()))
    path = os.path.join(out_dir, file_name(project, suffix="-sugarizer"))
    return _write_zip(path, out)


MIME = {
    ".html": "text/html", ".htm": "text/html", ".js": "application/javascript", ".css": "text/css",
    ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".mp3": "audio/mpeg", ".ogg": "audio/ogg",
    ".wav": "audio/wav", ".woff": "font/woff", ".woff2": "font/woff2", ".txt": "text/plain", ".xml": "text/xml",
}


def zim_picture(project, size=48):
    """The ZIM's picture, size pixels square: the game's icon (needs rsvg-convert), else a square of its colour."""
    if project.icon and project.icon.endswith(".svg"):
        from . import icons
        picture = icons.png_bytes(_read(project, project.icon), size)
        if picture:
            return picture
    if project.icon and project.icon.endswith(".png") and size == 48:
        return None   # a PNG icon of any size: Kiwix wants 48 pixels, so the colour square instead
    return platforms.solid_png(project.color) if size == 48 else None


def _add_pictures(creator, project):
    """Kiwix's library shows a ZIM's 48-pixel picture; a 96-pixel one is for screens with twice as many pixels.
    libzim 4 takes the picture first (add_illustration(png, 48, 48, 2.0)); before that, the size first."""
    for scale in (1, 2):
        png = zim_picture(project, 48 * scale)
        if not png:
            continue
        try:
            creator.add_illustration(png, 48, 48, float(scale))
        except TypeError:
            if scale == 1:
                creator.add_illustration(48, png)   # libzim before 4: one picture, 48 pixels


def build_zim(project, out_dir, files=None, main=None, name=None):
    """A ZIM file for Kiwix. Needs libzim (pip install libzim); raises ImportError without it.
    files, main, name: what goes in it, the page it opens on, and its file name (this build's zip's files,
    its start page, and <game>[-<package>]-<version>.zim when not given)."""
    from libzim.writer import Creator, Hint, Item, StringProvider
    main = main or project.entry

    class Entry(Item):
        def __init__(self, path, data, title=""):
            super().__init__()
            self.path, self.data, self.title = path, data, title

        def get_path(self):
            return self.path

        def get_title(self):
            return self.title

        def get_mimetype(self):
            return MIME.get(os.path.splitext(self.path)[1].lower(), "application/octet-stream")

        def get_contentprovider(self):
            return StringProvider(self.data)

        def get_hints(self):
            return {Hint.FRONT_ARTICLE: self.path == main}

    path = os.path.join(out_dir, name or file_name(project, ext=".zim"))
    files = files if files is not None else entries(project)
    check_no_counting(files, os.path.basename(path))
    os.makedirs(out_dir, exist_ok=True)
    if os.path.exists(path):
        os.remove(path)
    with Creator(path).config_indexing(False, platforms.zim_languages(project).split(",")[0]) as creator:
        creator.set_mainpath(main)
        for fname, data in files:
            if fname in ("imsmanifest.xml", "rachel-index.php", "rachel-icon.png", "edugame-hub.json", "README.txt"):
                continue
            creator.add_item(Entry(fname, data, project.title if fname == main else ""))
        meta = {
            "Name": project.slug, "Title": project.title[:30], "Description": (project.description or project.title)[:80],
            "Language": platforms.zim_languages(project), "Creator": ", ".join(project.authors) or "Unknown",
            "Publisher": ", ".join(project.authors) or "Unknown", "Date": time.strftime("%Y-%m-%d"),
            "Tags": "_category:games;edugame", "Source": project.id, "License": project.license or "unknown",
        }
        for key, value in meta.items():
            creator.add_metadata(key, value)
        _add_pictures(creator, project)
    return path


def game_zim(project, out_dir, repo=None):
    """One ZIM file for the whole game, <game>-<version>.zim: a game with packages and a menu page as its
    standalone copy (the menu first, every package and language behind one index.html); a game without packages
    as itself. A game with packages but no menu page has nothing to open on, so it gets one ZIM per package.
    Returns the paths made."""
    if not project.packages():
        return [build_zim(project, out_dir)]
    if not project.menu:
        return [build_zim(v, out_dir) for v in variants(project)]
    from . import pages
    return [build_zim(project, out_dir, files=pages.standalone_entries(project, repo=repo), main="index.html",
                      name=file_name(project, ext=".zim"))]


def zip_names(path):
    with zipfile.ZipFile(path) as z:
        return z.namelist()


def read_zip(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name)



def variants(project, package=None, languages=None, each_language=False, together=False):
    """The builds to make: every package (or the one asked for), each in every language or one at a time.
    together: for the all-languages bundle, without the separate languages (a package only in those is left out)."""
    pkgs = [package] if package else ([p["id"] for p in project.packages()] or [None])
    out = []
    for pkg in pkgs:
        if together and pkg and project.separate_languages:
            own = project.package_languages(next(p for p in project.packages() if p["id"] == pkg))
            keep = [c for c in own if c not in project.separate_languages and (not languages or c in languages)]
            if not keep:
                continue
            v = project.variant(pkg, keep if len(keep) < len(own) else languages)
            out.append(v)
            continue
        v = project.variant(pkg, languages)
        if each_language:
            for code in v.languages:
                one = v.variant(pkg, [code]) if pkg else project.variant(None, [code])
                one.one_language = True
                out.append(one)
        else:
            out.append(v)
    return out


def _bundle_note(project):
    """What a bundle's README.txt says its zips are for. With a menu page, RACHEL is better with the standalone copy."""
    if "standalone" not in project.release()["files"]:
        return ["One zip for each part of the game. Add each one on its own: to a channel in Kolibri Studio",
                "as an HTML5 app, to Moodle as a SCORM package, or unzipped as a RACHEL module.", ""]
    from . import pages
    return ["One zip for each part of the game, for Kolibri, Moodle, and other learning systems. Add each one on",
            "its own, so each can be a lesson: to a channel in Kolibri Studio as an HTML5 app, or to Moodle as a",
            "SCORM package.", "",
            "For RACHEL, use %s instead: the whole game as one module, with its menu." % pages.standalone_name(project),
            "(To have only some parts on RACHEL, unzip their zips there instead, each in a folder of its own.)", ""]


def build_bundles(project, out_dir, languages=None, everything=True, each=None):
    """Release bundles for a game with packages (one zip per lesson, map or level pack): zips of zips, so a
    release has a few files however many packages there are. A learning system still needs each package's own
    zip, so a bundle holds them as they are (stored, not compressed again):

      <game>-all-languages-<version>.zip    each package's zip with every language (but the separate languages)
      <game>-<language>-<version>.zip       each package's zip in that language, for the packages that have it

(and cli's bundle adds <game>-standalone-<version>.zip, the site's standalone copy, when there's a menu page).

    Each bundle has a README.txt listing its zips. everything: make the all-languages bundle; each: the languages
    that get a bundle of their own, in that order (every language when not given). Returns the paths made."""
    import tempfile
    work = tempfile.mkdtemp(prefix="edugame-bundle-")
    try:
        groups = [("all-languages", "every language", variants(project, languages=languages, together=True))] \
            if everything else []
        by_language = {}
        for v in variants(project, languages=languages, each_language=True):
            by_language.setdefault(v.language, []).append(v)
        order = project.variant(None, languages).languages if languages else project.languages
        if each is not None:
            order = [c for c in each if c in order]
        for code in order:
            if code in by_language:
                groups.append((code, code, by_language[code]))
        # Every package's zip first, then the bundles: a bundle written inside the game's folder must never
        # find its way into a zip made after it.
        built = []
        for name, what, vs in groups:
            built.append((name, what, [(os.path.basename(build_zip(v, os.path.join(work, name))), v) for v in vs]))
        made = []
        for name, what, zips in built:
            lines = ["%s %s: %s" % (project.title, project.version, what), ""] + _bundle_note(project)
            lines += ["  %s  %s" % (z, v.title) for z, v in zips]
            path = os.path.join(out_dir, "%s-%s-%s.zip" % (project.slug, name, project.version))
            os.makedirs(os.path.abspath(out_dir), exist_ok=True)
            tmp = path + ".part"
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:
                info = zipfile.ZipInfo("README.txt", ZIP_DATE)
                info.external_attr = 0o644 << 16
                z.writestr(info, ("\n".join(lines) + "\n").encode("utf-8"), zipfile.ZIP_DEFLATED)
                for zname, _ in zips:
                    with open(os.path.join(work, name, zname), "rb") as f:
                        info = zipfile.ZipInfo(zname, ZIP_DATE)
                        info.external_attr = 0o644 << 16
                        z.writestr(info, f.read())
            os.replace(tmp, path)
            made.append(path)
        return made
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build_all(project, out_dir, package=None, languages=None, each_language=False,
              sugarizer=False, sugar_lib=None, zim=False):
    """Every zip asked for. Returns the paths made; raises ImportError for --zim without libzim.
    zim: one ZIM for the whole game (game_zim), or for the one package or languages asked for."""
    made = []
    for v in variants(project, package, languages, each_language):
        made.append(build_zip(v, out_dir))
        if sugarizer:
            made.append(build_sugarizer(v, out_dir, sugar_lib))
    if zim:
        if package or languages:
            made += [build_zim(v, out_dir) for v in variants(project, package, languages)]
        else:
            made += game_zim(project, out_dir)
    return made


def build_release(project, out_dir, repo=None, bundles=False, each_language=False):
    """Every file a published release gets (_release_files), in out_dir. They're made in a folder outside the game and
    moved at the end: game.yml's out_dir is inside the game, where each file would take in the ones made before it."""
    import tempfile
    work = tempfile.mkdtemp(prefix="edugame-release-")
    try:
        made = _release_files(project, work, repo=repo, each_language=each_language)
        os.makedirs(out_dir, exist_ok=True)
        moved = []
        for path in made:
            to = os.path.join(out_dir, os.path.basename(path))
            if os.path.exists(to):
                os.remove(to)
            moved.append(shutil.move(path, to))
        return moved
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _release_files(project, out_dir, repo=None, each_language=False):
    """Every file a published release gets, as edugame.json's "release" says (Project.release: "files" and
    "languages"). A game with packages gets bundles (zips of its packages' zips); a game without, plain zips.
    each_language is one of game.yml's old inputs, and adds "languages" (the other, bundles, changes nothing now: games
    with packages always get them). Returns the paths made; raises ImportError when the release has a
    ZIM file and libzim isn't installed."""
    settings = project.release()
    files, codes = settings["files"], settings["languages"]
    if each_language and "languages" not in files and len(project.languages) > 1:
        files = files + ["languages"]
    if "zim" in files:
        import libzim.writer  # noqa: F401  (before any work: the release has a ZIM file)
    made = []
    if project.packages():
        if "game" in files or "languages" in files:
            made += build_bundles(project, out_dir, everything="game" in files,
                                  each=codes if "languages" in files else [])
        if "packages" in files:
            made += build_all(project, out_dir)
        if "standalone" in files:
            from . import pages
            made.append(pages.standalone_zip(project, out_dir, repo=repo))
    else:
        if "game" in files:
            made += build_all(project, out_dir)
        if "languages" in files:
            for code in codes:
                one = project.variant(None, [code])
                one.one_language = True
                made.append(build_zip(one, out_dir))
    if "icons" in files:
        from . import icons
        import tempfile
        work = tempfile.mkdtemp(prefix="edugame-icons-")
        try:
            written, _pngs = icons.make(project, work)   # PNG sizes when rsvg-convert is installed
            made.append(icons.write_zip(project, written, out_dir))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    if "zim" in files:
        made += game_zim(project, out_dir, repo=repo)
    return made
