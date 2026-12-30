import json
import os
import re
import xml.etree.ElementTree as ET
import zipfile

import pytest

from edugame import build, platforms, project as projects
from tests.helpers import EXAMPLES, GAMES, copy_game
from tests.test_languages import problems


def number_hunt():
    return projects.load(os.path.join(EXAMPLES, "number-hunt"))


def config_of(text):
    return json.loads(re.search(r"window\.EDUGAME_CONFIG = (.*);\s*$", text, re.S).group(1))


def test_the_universal_zip_has_every_platforms_files(tmp_path):
    p = number_hunt()
    path = build.build_zip(p, str(tmp_path))
    assert os.path.basename(path) == "number-hunt-1.0.0.zip"
    names = build.zip_names(path)
    for name in ("index.html", "game.js", "edugame.js", "edugame-config.js", "edugame-hub.json", "imsmanifest.xml", "rachel-index.php"):
        assert name in names, name
    assert not any(n.startswith("lang/") or n == "edugame.json" or "/" in n and n.endswith("/") for n in names)
    cfg = config_of(build.read_zip(path, "edugame-config.js").decode())
    assert cfg["id"] == p.id and cfg["languages"] == ["en", "fr"] and cfg["strings"]["fr"]["title"] == "Chasse au nombre"
    assert cfg["settings"] == [{"key": "max", "default": 100}]
    assert cfg["scoring"]["grade"] == {"field": "score", "full": 1, "zero": 20}
    assert [f["key"] for f in cfg["scoring"]["fields"]] == ["score", "time", "plays"] and cfg["scoring"]["primary"] == "score"


def test_building_twice_gives_the_same_zip(tmp_path):
    a = open(build.build_zip(number_hunt(), str(tmp_path / "a")), "rb").read()
    b = open(build.build_zip(number_hunt(), str(tmp_path / "b")), "rb").read()
    assert a == b


def test_scorm_manifest_lists_every_file():
    p = number_hunt()
    files = sorted(set(p.files()) | set(build.generated(p)))
    root = ET.fromstring(build.generated(p)["imsmanifest.xml"].encode())
    ns = {"c": "http://www.imsproject.org/xsd/imscp_rootv1p1p2", "a": "http://www.adlnet.org/xsd/adlcp_rootv1p2"}
    assert root.find("c:metadata/c:schemaversion", ns).text == "1.2"
    res = root.find("c:resources/c:resource", ns)
    assert res.get("href") == "index.html" and res.get("{http://www.adlnet.org/xsd/adlcp_rootv1p2}scormtype") == "sco"
    assert sorted(f.get("href") for f in res.findall("c:file", ns)) == files
    assert root.find("c:organizations/c:organization/c:title", ns).text == "Number Hunt"


def test_rachel_index_links_the_game_in_its_folder():
    text = platforms.rachel_index(number_hunt())
    assert '<a href="<?php echo $dir ?>/index.html">Number Hunt</a>' in text
    assert 'src="<?php echo $dir ?>/icon.svg"' in text


def test_sugarizer_activity(tmp_path):
    p = number_hunt()
    path = build.build_sugarizer(p, str(tmp_path))
    names = build.zip_names(path)
    assert all(n.startswith("NumberHunt.activity/") for n in names)
    assert "NumberHunt.activity/activity/activity.info" in names and "NumberHunt.activity/activity/activity-icon.svg" in names
    assert "NumberHunt.activity/imsmanifest.xml" not in names
    info = build.read_zip(path, "NumberHunt.activity/activity/activity.info").decode()
    assert "bundle_id = org.togetherings.number-hunt" in info and "activity_version = 10000" in info
    assert "exec = sugar-activity-web" in info
    cfg = config_of(build.read_zip(path, "NumberHunt.activity/edugame-config.js").decode())
    assert cfg["sugarizer"] is False  # no sugar-web, so saves stay in the browser


def test_sugarizer_with_sugar_web_saves_to_the_journal(tmp_path):
    lib = tmp_path / "lib"
    (lib / "sugar-web" / "activity").mkdir(parents=True)
    (lib / "require.js").write_text("// require")
    (lib / "sugar-web" / "activity" / "activity.js").write_text("// activity")
    path = build.build_sugarizer(number_hunt(), str(tmp_path / "out"), str(lib))
    names = build.zip_names(path)
    assert "NumberHunt.activity/lib/require.js" in names and "NumberHunt.activity/lib/sugar-web/activity/activity.js" in names
    page = build.read_zip(path, "NumberHunt.activity/index.html").decode()
    assert page.index("lib/require.js") < page.index("edugame-config.js") < page.index('src="edugame.js"')
    assert config_of(build.read_zip(path, "NumberHunt.activity/edugame-config.js").decode())["sugarizer"] is True
    with pytest.raises(ValueError):
        build.build_sugarizer(number_hunt(), str(tmp_path / "out"), str(tmp_path))


def test_small_helpers():
    assert platforms.sugar_version("1.2.3") == 10203 and platforms.sugar_version("0.10") == 1000
    png = platforms.solid_png("#2f6f8f")
    assert png.startswith(b"\x89PNG") and png[16:24] == b"\x00\x00\x00\x30\x00\x00\x00\x30"
    p = number_hunt()
    assert platforms.zim_languages(p) == "eng,fra"
    assert "NumberHunt" == platforms.activity_folder_name(p)


def test_zim_for_kiwix(tmp_path):
    reader = pytest.importorskip("libzim.reader")
    path = build.build_zim(number_hunt(), str(tmp_path))
    zim = reader.Archive(path)
    main = zim.main_entry
    while main.is_redirect:
        main = main.get_redirect_entry()
    assert main.path == "index.html"
    assert bytes(zim.get_entry_by_path("edugame.js").get_item().content).startswith(b"/* Edugame")
    assert bytes(zim.get_metadata("Language")).decode() == "eng,fra"
    assert not zim.has_entry_by_path("imsmanifest.xml")
    assert zim.has_illustration(48), "the 48-pixel picture Kiwix's library shows"


def test_one_zim_for_a_game_with_packages(tmp_path):
    # Its standalone copy: the menu first, every package and language behind one index.html, in one file.
    pytest.importorskip("libzim.reader")
    from tests.test_site import with_menu
    p = projects.load(with_menu(tmp_path))
    made = build.game_zim(p, str(tmp_path / "out"))
    assert [os.path.basename(m) for m in made] == ["%s-%s.zim" % (p.slug, p.version)]
    zim = pytest.importorskip("libzim.reader").Archive(made[0])
    main = zim.main_entry
    while main.is_redirect:
        main = main.get_redirect_entry()
    assert main.path == "index.html"
    for name in ("index.html", "site/pages.js", "site/router.js", "edugame.js"):
        assert zim.has_entry_by_path(name), name
    pages_js = bytes(zim.get_entry_by_path("site/pages.js").get_item().content).decode()
    assert "lesson-01" in pages_js and "lesson-02" in pages_js, "every package behind the one index.html"
    for name in ("README.txt", "imsmanifest.xml", "rachel-index.php", "rachel-icon.png"):
        assert not zim.has_entry_by_path(name), name
    assert zim.has_illustration(48)


def test_build_zim_makes_one_for_the_whole_game(tmp_path):
    pytest.importorskip("libzim.writer")
    from tests.test_site import with_menu
    p = projects.load(with_menu(tmp_path))
    made = build.build_all(p, str(tmp_path / "out"), zim=True)
    assert [os.path.basename(m) for m in made if m.endswith(".zim")] == ["%s-%s.zim" % (p.slug, p.version)]
    one = build.build_all(p, str(tmp_path / "one"), package="lesson-01", zim=True)
    assert [os.path.basename(m) for m in one if m.endswith(".zim")] == ["%s-lesson-01-%s.zim" % (p.slug, p.version)]


def test_release_settings(tmp_path):
    from tests.test_languages import edit, packaged
    every = ["game", "languages", "icons", "zim"]
    assert number_hunt().release() == {"files": every, "languages": ["en", "fr"]}
    folder = packaged(tmp_path)
    assert projects.load(folder).release()["files"] == every, "no menu page, so no standalone copy"
    edit(folder, lambda d: d.update(release={"files": ["game", "packages", "zim"], "languages": ["fr"]}))
    assert projects.load(folder).release() == {"files": ["game", "packages", "zim"], "languages": ["fr"]}
    for bad, says in (({"zim": False}, "release must be like"), ({"files": ["pdf"]}, "release.files must list"),
                      ({"files": ["game", "game"]}, "release.files must list"), ({"languages": ["de"]}, "release.languages"),
                      ({"files": ["standalone"]}, '"standalone" needs a menu page'), (["zim"], "release must be like")):
        edit(folder, lambda d: d.update(release=bad))
        assert any(x.startswith(says) or says in x for x in problems(folder)), (bad, problems(folder))
    game = copy_game("saved", tmp_path / "plain")
    edit(game, lambda d: d.update(release={"files": ["game", "packages"]}))
    assert any('"packages" and "standalone" are for a game with packages' in x for x in problems(game))


def names_of(made):
    return sorted(os.path.basename(m) for m in made)


def test_a_release_without_packages(tmp_path):
    # The game in every language, and in each one on its own
    pytest.importorskip("libzim.writer")
    made = build.build_release(number_hunt(), str(tmp_path))
    assert names_of(made) == ["number-hunt-1.0.0-icons.zip", "number-hunt-1.0.0.zim", "number-hunt-1.0.0.zip",
                              "number-hunt-en-1.0.0.zip", "number-hunt-fr-1.0.0.zip"]
    assert build.zip_names(str(tmp_path / "number-hunt-fr-1.0.0.zip"))


def test_a_release_with_packages_gets_bundles_and_one_zim(tmp_path):
    pytest.importorskip("libzim.writer")
    from tests.test_site import with_menu
    p = projects.load(with_menu(tmp_path))
    v, s = p.version, p.slug
    made = build.build_release(p, str(tmp_path / "out"))
    assert names_of(made) == sorted(["%s-all-languages-%s.zip" % (s, v), "%s-en-%s.zip" % (s, v), "%s-fr-%s.zip" % (s, v),
                                     "%s-standalone-%s.zip" % (s, v), "%s-%s-icons.zip" % (s, v), "%s-%s.zim" % (s, v)])


def test_a_release_made_inside_the_game_holds_no_other_release_file(tmp_path):
    """game.yml makes them in release/, in the game's own folder (0.8.0's files held each other)."""
    from tests.test_site import with_menu
    folder = with_menu(tmp_path)
    path = os.path.join(folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["release"] = {"files": ["game", "languages", "standalone", "icons"]}     # no ZIM file: it needs libzim
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    outside, inside = str(tmp_path / "outside"), os.path.join(folder, "release")
    for _ in range(2):                                  # the second time, the first one's files are already there
        build.build_release(projects.load(folder), outside)
        build.build_release(projects.load(folder), inside)
        assert sorted(os.listdir(inside)) == sorted(os.listdir(outside))
        for name in os.listdir(inside):
            assert os.path.getsize(os.path.join(inside, name)) == os.path.getsize(os.path.join(outside, name)), name
    assert not [name for name, _data in build.entries(projects.load(folder)) if name.startswith("release/")]


def test_a_release_takes_only_what_edugame_json_asks_for(tmp_path):
    from tests.test_languages import edit
    from tests.test_site import with_menu
    folder = with_menu(tmp_path)
    p0 = projects.load(folder)
    v, s = p0.version, p0.slug
    # Only French gets a file of its own; and the packages' zips loose instead of the all-languages bundle
    edit(folder, lambda d: d.update(release={"files": ["languages", "packages"], "languages": ["fr"]}))
    made = build.build_release(projects.load(folder), str(tmp_path / "out"))
    assert names_of(made) == sorted(["%s-fr-%s.zip" % (s, v), "%s-lesson-01-%s.zip" % (s, v), "%s-lesson-02-%s.zip" % (s, v)])
    # game.yml's old each-language input adds a file for each language
    edit(folder, lambda d: d.update(release={"files": ["game"]}))
    made = build.build_release(projects.load(folder), str(tmp_path / "each"), each_language=True)
    assert names_of(made) == sorted(["%s-all-languages-%s.zip" % (s, v), "%s-en-%s.zip" % (s, v), "%s-fr-%s.zip" % (s, v)])


def test_edugame_hub_installs_the_zip(tmp_path):
    pack = pytest.importorskip("edugame_hub.pack")
    from edugame_hub.sources import ZipSource

    for folder in GAMES:
        path = build.build_zip(projects.load(folder), str(tmp_path))
        manifest, found = pack.verify(ZipSource(path))
        assert found == [], (folder, found)


def test_edugame_hub_reads_scores_the_helper_saves():
    channel = pytest.importorskip("edugame_hub.channel")
    from edugame_hub import manifest as mf

    m = mf.validate(number_hunt().hub_manifest())
    # What edugame.js puts in cmi.suspend_data after two rounds: the fields' values, in order.
    saved = {"SCORM": {"cmi": {"suspend_data": json.dumps({"_v": 1, "_save": None, "main": [7, 21.4, 2]})}}}
    assert channel.read_boards(m.channel_spec, saved) == {"main": {"score": 7, "time": 21.4, "plays": 2}}


def test_new_game_from_a_template(tmp_path):
    from edugame import cli

    folder = str(tmp_path / "star-steps")
    cli.main(["new", folder, "--type", "scored"])
    p = projects.load(folder)
    assert p.id == "org.example.star-steps" and p.title == "Star steps" and p.type == "scored"
    cli.main(["translate", folder, "pt"])
    p = projects.load(folder)
    assert p.languages == ["en", "fr", "pt"] and p.strings["pt"]["title"] == "Star steps"
    copy = copy_game("saved", tmp_path)
    cli.main(["build", copy, "-o", str(tmp_path / "dist"), "--sugarizer"])
    assert sorted(os.listdir(str(tmp_path / "dist"))) == ["my-game-0.1.0-sugarizer.zip", "my-game-0.1.0.zip"]


def test_preview_server_rebuilds_when_the_game_changes(tmp_path):
    import threading
    import urllib.request

    from edugame import cli

    folder = copy_game("saved", tmp_path)
    server = cli.make_preview_server(folder, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    try:
        assert b"edugame-test-scorm" in urllib.request.urlopen(base).read()  # redirected to the test page
        assert b"edugame.js" in urllib.request.urlopen(base + "game/index.html").read()
        with open(os.path.join(folder, "lang", "en.json"), "w") as f:
            json.dump({"title": "Changed title"}, f)
        urllib.request.urlopen(base + "game/index.html").read()
        assert b"Changed title" in urllib.request.urlopen(base + "game/edugame-config.js").read()
    finally:
        server.shutdown()
        server.server_close()


def test_github_pages_site_counts_visits_but_the_zips_never_do(tmp_path):
    from edugame import pages

    p = number_hunt()
    site = str(tmp_path / "site")
    assert pages.build_pages(p, site, goatcounter="togetherings", repo="togetherings-org/edugame-kit") == "togetherings"
    # Not a full-screen game: the bare address is the game itself; old links to play/ go there.
    game = open(os.path.join(site, "index.html")).read()
    assert 'data-goatcounter="https://togetherings.goatcounter.com/count"' in game
    assert game.index("goatcounter") < game.lower().index("</head>")
    assert "edugame:finish" in game and 'base + "counter/" + encodeURIComponent(path) + ".json"' in game
    assert 'querySelectorAll("[data-eg=views]")' in game
    config = config_of(open(os.path.join(site, "edugame-config.js")).read())
    assert config["links"]["release"] == "https://github.com/togetherings-org/edugame-kit/releases/latest"
    assert config["icon"] == "icon.svg"
    assert "location.replace('../'" in open(os.path.join(site, "play", "index.html")).read()
    assert os.path.exists(os.path.join(site, ".nojekyll"))
    assert not os.path.exists(os.path.join(site, "imsmanifest.xml"))
    assert json.load(open(os.path.join(site, "site.json")))["kind"] == "game"
    # Built again without a code: no counting at all.
    assert pages.build_pages(p, site) is None
    assert "goatcounter" not in open(os.path.join(site, "index.html")).read().lower()
    with pytest.raises(ValueError):
        pages.build_pages(p, site, goatcounter="https://x.goatcounter.com")
    # The zips for every platform never count anything, and the helper itself has no counting in it.
    for path in (build.build_zip(p, str(tmp_path)), build.build_sugarizer(p, str(tmp_path))):
        with zipfile.ZipFile(path) as z:
            assert not any(build.COUNTING.search(z.read(n)) for n in z.namelist()), path
    assert not build.COUNTING.search(build.helper_js().encode("utf-8"))


def test_a_release_file_with_visit_counting_is_refused(tmp_path):
    folder = copy_game("number-hunt", tmp_path)
    with open(os.path.join(folder, "index.html"), encoding="utf-8") as f:
        html = f.read()
    with open(os.path.join(folder, "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("</head>", '<script data-goatcounter="https://x.goatcounter.com/count" '
                                        'async src="//gc.zgo.at/count.js"></script>\n</head>'))
    p = projects.load(folder)
    for make in (build.build_zip, build.build_sugarizer):
        with pytest.raises(ValueError, match="only the game's website"):
            make(p, str(tmp_path / "out"))
    assert not os.listdir(str(tmp_path / "out")) if os.path.isdir(str(tmp_path / "out")) else True
    with pytest.raises(ValueError, match="index.html"):
        build.check_no_counting([("index.html", b"<script src='//GC.ZGO.AT/count.js'></script>")])
    build.check_no_counting([("index.html", b"<p>Views</p>")])


def test_a_full_screen_game_gets_a_front_page(tmp_path):
    from edugame import pages

    folder = copy_game("number-hunt", tmp_path)
    with open(os.path.join(folder, "edugame.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["options"] = dict(data.get("options", {}), header=False)
    data["pages"] = {"front": {"buttons": ["how_to_play", "about", "options"], "options": ["appearance", "text_size"],
                               "keys": [{"keys": [{"keys": ["Enter"], "does": "description"}]}]}}
    with open(os.path.join(folder, "edugame.json"), "w", encoding="utf-8") as f:
        json.dump(data, f)
    assert not problems(folder)
    p = projects.load(folder)
    site = str(tmp_path / "site")
    pages.build_pages(p, site, goatcounter="togetherings", repo="owner/game")
    front = open(os.path.join(site, "index.html")).read()
    assert 'href="play/" data-t="kit.play">Play</a>' in front and 'lang="fr">Français</a>' in front
    assert '<script src="play/edugame-config.js"></script>' in front and '<script src="play/edugame.js"></script>' in front
    assert front.index("play/edugame-config.js") < front.index("c.front = true") < front.index("play/edugame.js")
    assert '"buttons": ["how_to_play", "about", "options"]' in front and '"panel": ["appearance", "text_size"]' in front
    assert '"header": true' in front and '"release": "https://github.com/owner/game/releases/latest"' in front
    assert 'EduGame.addKeys({"keys": [{"keys": ["Enter"], "does": "description"}], "id": "front-0"})' in front
    assert '<section class="get" data-eg="get" hidden></section>' in front
    assert '<footer data-eg="footer">' in front and '<span data-eg="views"></span>' in front
    assert front.count("data-goatcounter=") == 1 and front.count('querySelectorAll("[data-eg=views]")') == 1
    game = open(os.path.join(site, "play", "index.html")).read()
    assert "data-goatcounter=" in game and 'querySelectorAll("[data-eg=views]")' in game
    assert "links" not in config_of(open(os.path.join(site, "play", "edugame-config.js")).read())
    assert json.load(open(os.path.join(site, "site.json")))["kind"] == "front"


def test_front_page_and_header_settings_are_checked(tmp_path):
    folder = copy_game("number-hunt", tmp_path)
    path = os.path.join(folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        base = json.load(f)

    def problems_with(**changes):
        data = dict(base, **changes)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        return problems(folder)

    assert not problems_with(options={"buttons": ["about"], "panel": ["appearance", "game"], "footer": False})
    assert any("options.buttons" in x for x in problems_with(options={"buttons": ["keys"]}))
    assert any("options.panel" in x for x in problems_with(options={"panel": "appearance"}))
    assert any("footer" in x for x in problems_with(options={"footer": "no"}))
    assert not problems_with(pages={"front": {}})
    assert any("pages.front.options" in x for x in problems_with(pages={"front": {"options": ["game"]}}))
    assert any("pages.front.keys" in x for x in problems_with(pages={"front": {"keys": [{"keys": [{"keys": ["a"]}]}]}}))
    assert any("pages.front must be" in x for x in problems_with(pages={"front": {"play": True}}))
    assert any("needs the word keys.up" in x
               for x in problems_with(pages={"front": {"keys": [{"keys": [{"keys": ["w"], "does": "keys.up"}]}]}}))


def test_new_game_with_a_github_pages_workflow(tmp_path):
    from edugame import cli

    folder = str(tmp_path / "puzzle")
    cli.main(["new", folder, "--github"])
    workflow = open(os.path.join(folder, ".github", "workflows", "pages.yml")).read()
    assert "edugame-kit/.github/workflows/game-pages.yml@v" in workflow and "pages: write" in workflow
    assert not any(n.startswith(".github") for n in projects.load(folder).files())
    build_workflow = open(os.path.join(folder, ".github", "workflows", "build.yml")).read()
    assert "edugame-kit/.github/workflows/game.yml@v" in build_workflow and "contents: write" in build_workflow


def test_the_template_repository_is_a_working_game(tmp_path):
    import importlib.util

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("make_template_repo", os.path.join(root, "tools", "make_template_repo.py"))
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    out = tool.make(str(tmp_path / "template"))
    names = sorted(os.listdir(out))
    assert {"README.md", "edugame.json", "index.html", "lang", ".github"} <= set(names)
    with open(os.path.join(out, "README.md"), encoding="utf-8") as f:
        assert "Use this template" in f.read()
    p = projects.load(out)
    assert p.id == "org.example.my-game" and p.title == "My game" and not projects.missing_strings(p)
    assert "README.md" not in p.files()          # notes for the repository, not part of the game
    build.build_folder(p, str(tmp_path / "built"))


def test_bundles_hold_each_package_zip_once_per_language(tmp_path):
    import zipfile
    from tests.test_languages import packaged
    p = projects.load(packaged(tmp_path))          # lesson-01 (en, fr) and lesson-02 (fr only)
    made = build.build_bundles(p, str(tmp_path / "bundles"))
    names = [os.path.basename(m) for m in made]
    assert names == ["%s-all-languages-%s.zip" % (p.slug, p.version), "%s-en-%s.zip" % (p.slug, p.version),
                     "%s-fr-%s.zip" % (p.slug, p.version)]
    inside = {n: zipfile.ZipFile(m).namelist() for n, m in zip(names, made)}
    v = p.version
    assert inside[names[0]] == ["README.txt", "%s-lesson-01-%s.zip" % (p.slug, v), "%s-lesson-02-%s.zip" % (p.slug, v)]
    assert inside[names[1]] == ["README.txt", "%s-lesson-01-en-%s.zip" % (p.slug, v)]            # lesson 2 has no English
    assert inside[names[2]] == ["README.txt", "%s-lesson-01-fr-%s.zip" % (p.slug, v), "%s-lesson-02-fr-%s.zip" % (p.slug, v)]
    with zipfile.ZipFile(made[2]) as z:
        inner = z.getinfo("%s-lesson-02-fr-%s.zip" % (p.slug, v))
        assert inner.compress_type == zipfile.ZIP_STORED                       # zips aren't compressed twice
        readme = z.read("README.txt").decode("utf-8")
        assert "%s-lesson-02-fr-%s.zip" % (p.slug, v) in readme and "Kolibri Studio" in readme
        import io
        lesson = zipfile.ZipFile(io.BytesIO(z.read("%s-lesson-02-fr-%s.zip" % (p.slug, v)))).namelist()
        assert "lessons/02/fr.json.js" in lesson and "index.html" in lesson                      # a whole game zip


def test_bundles_written_inside_the_game_never_end_up_in_its_zips(tmp_path):
    # The Build workflow runs "edugame bundle . -o bundles": the bundles land inside the game's folder.
    import io
    import zipfile
    from tests.test_languages import packaged
    folder = packaged(tmp_path)
    first = build.build_bundles(projects.load(folder), os.path.join(folder, "bundles"))
    sizes = [os.path.getsize(m) for m in first]
    again = build.build_bundles(projects.load(folder), os.path.join(folder, "bundles"))      # with the first ones there
    assert [os.path.getsize(m) for m in again] == sizes
    for m in again:
        with zipfile.ZipFile(m) as z:
            for name in z.namelist():
                if name.endswith(".zip"):
                    inner = zipfile.ZipFile(io.BytesIO(z.read(name))).namelist()
                    assert not any(n.startswith("bundles/") or n.endswith(".zip") for n in inner), (m, name)
