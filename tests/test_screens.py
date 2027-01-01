import json
import os

import pytest

from edugame import build, cli, pages, project as projects, screens
from tests.helpers import EXAMPLES, copy_game
from tests.test_languages import packaged
from tests.test_project import edit, problems

HUNT = os.path.join(EXAMPLES, "number-hunt")


def test_no_zip_and_no_game_on_a_website_has_the_screens_scripts(tmp_path):
    p = projects.load(HUNT)
    assert os.path.isfile(os.path.join(HUNT, *screens.LIST.split("/")))
    for name, data in build.entries(p):
        assert "screens" not in name, name
        assert b"EduGameScreens" not in data, name
    site = str(tmp_path / "site")
    pages.build_pages(p, site)
    for root, _, names in os.walk(site):
        if os.path.relpath(root, site).split(os.sep)[0] != "screens":
            assert not any("screens" in n for n in names), (root, names)
    game = open(os.path.join(site, "index.html"), encoding="utf-8").read()
    assert "edugame-screens" not in game


def test_the_copy_loads_the_screens_before_the_helper_and_has_an_id_of_its_own(tmp_path):
    p = projects.load(HUNT)
    assert screens.make(p, str(tmp_path)) == ["game"]
    html = (tmp_path / "game" / "index.html").read_text(encoding="utf-8")
    order = [html.index(x) for x in ("edugame-config.js", "edugame-screens.js", "edugame-screens-own.js", '"edugame.js"', "game.js\"></script>\n</body>")]
    assert order == sorted(order)
    config = (tmp_path / "game" / "edugame-config.js").read_text(encoding="utf-8")
    assert '"id": "org.togetherings.number-hunt.screens"' in config       # so it can never reach the game's own save
    page = (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "{data}" not in page and "{title}" not in page and "Number Hunt" in page


def test_a_website_has_the_page_only_when_the_game_says_so(tmp_path):
    folder = copy_game("memory-match", tmp_path)
    site = str(tmp_path / "site")
    pages.build_pages(projects.load(folder), site)
    assert not os.path.exists(os.path.join(site, "screens"))
    assert '"screens"' not in open(os.path.join(site, "edugame-config.js"), encoding="utf-8").read()
    edit(folder, pages={"screens": True})
    pages.build_pages(projects.load(folder), site)
    assert os.path.isfile(os.path.join(site, "screens", "index.html"))       # with no list of its own: the kit's screens
    assert '"screens": "screens/"' in open(os.path.join(site, "edugame-config.js"), encoding="utf-8").read()


def test_packages_get_a_copy_each_the_first_one_unless_the_game_says(tmp_path):
    folder = packaged(tmp_path)
    p = projects.load(folder)
    assert screens.chosen_packages(p) == ["lesson-01"] and screens.chosen_packages(p, "lesson-02") == ["lesson-02"]
    edit(folder, pages={"screens": {"packages": ["lesson-01", "lesson-02"]}})
    assert screens.make(projects.load(folder), str(tmp_path / "out")) == ["game-lesson-01", "game-lesson-02"]
    edit(folder, pages={"screens": {"packages": ["lesson-09"]}})
    assert "pages.screens must be true" in problems(folder)


def test_the_menu_sites_pages_link_to_it_and_the_standalone_copy_does_not(tmp_path):
    folder = packaged(tmp_path)
    cli.main(["menu", folder])
    data = json.load(open(os.path.join(folder, "edugame.json"), encoding="utf-8"))
    edit(folder, pages=dict(data["pages"], screens=True))
    p = projects.load(folder)
    site = str(tmp_path / "site")
    pages.build_pages(p, site)
    assert '"screens": "../screens/"' in open(os.path.join(site, "en", "edugame-config.js"), encoding="utf-8").read()
    assert '"screens": "../../screens/"' in open(os.path.join(site, "en", "lesson-01", "edugame-config.js"), encoding="utf-8").read()
    assert not any(b'"screens"' in data for _, data in pages.standalone_entries(p))


@pytest.mark.parametrize("bad", ["yes", {}, {"packages": []}, {"pictures": []}])
def test_a_wrong_setting_is_named(tmp_path, bad):
    folder = copy_game("saved", tmp_path)
    edit(folder, pages={"screens": bad})
    assert "pages.screens must be true" in problems(folder)
