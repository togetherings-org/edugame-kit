import json
import os

import pytest

from edugame import build, pages, project as projects
from tests.helpers import EXAMPLES, copy_game
from tests.test_languages import packaged
from tests.test_project import edit, problems

HUNT = os.path.join(EXAMPLES, "number-hunt")


@pytest.fixture(autouse=True)
def no_variables(monkeypatch):
    monkeypatch.delenv("EDUGAME_ISSUE_FORM", raising=False)
    monkeypatch.delenv("EDUGAME_REPORT_EMAIL", raising=False)


def read(*path):
    with open(os.path.join(*path), encoding="utf-8") as f:
        return f.read()


def test_the_website_has_it_and_no_zip_does(tmp_path):
    p = projects.load(HUNT)
    site = str(tmp_path / "site")
    pages.build_pages(p, site, repo="a/b")
    html = read(site, "index.html")
    assert html.index("edugame-report.js") < html.index("edugame-config.js")       # first, so it sees the others' errors
    assert '"repo": "a/b"' in read(site, "edugame-report.js")
    assert "edugame-report.js" not in read(site, "screens", "game", "index.html")  # the screens page has a link of its own
    for name, data in build.entries(p):
        assert "report" not in name and b"EDUGAME_REPORT" not in data, name


def test_every_page_of_a_menu_site_loads_it_and_the_standalone_copy_does_not(tmp_path):
    folder = packaged(tmp_path)
    from edugame import cli
    cli.main(["menu", folder])
    p = projects.load(folder)
    site = str(tmp_path / "site")
    pages.build_pages(p, site, repo="a/b")
    assert 'src="../edugame-report.js"' in read(site, "en", "index.html")
    assert 'src="../../edugame-report.js"' in read(site, "en", "lesson-01", "index.html")
    assert "edugame-report.js" not in read(site, "index.html")                     # only chooses the language
    assert not any("report" in n or b"EDUGAME_REPORT" in d for n, d in pages.standalone_entries(p, repo="a/b"))


def test_without_a_repository_or_when_turned_off_there_is_none(tmp_path):
    folder = copy_game("saved", tmp_path)
    assert pages.report_config(projects.load(folder), None) is None
    assert pages.report_config(projects.load(folder), "a/b")["form"] is None
    edit(folder, pages={"report": False})
    assert pages.report_config(projects.load(folder), "a/b") is None


def test_a_games_own_settings_come_before_githubs_variables(tmp_path, monkeypatch):
    folder = copy_game("saved", tmp_path)
    monkeypatch.setenv("EDUGAME_ISSUE_FORM", "1-problem.yml")
    monkeypatch.setenv("EDUGAME_REPORT_EMAIL", "us@example.org")
    made = pages.report_config(projects.load(folder), "a/b")
    assert (made["form"], made["email"]) == ("1-problem.yml", "us@example.org")
    edit(folder, pages={"report": {"form": "bug.yml"}})
    made = pages.report_config(projects.load(folder), "a/b")
    assert (made["form"], made["email"]) == ("bug.yml", "us@example.org")
    monkeypatch.setenv("EDUGAME_REPORT_EMAIL", "not an address")
    with pytest.raises(ValueError, match="EDUGAME_REPORT_EMAIL"):
        pages.report_config(projects.load(folder), "a/b")


@pytest.mark.parametrize("bad", ["yes", {}, {"form": "../x.yml"}, {"email": "nobody"}, {"repo": "a/b"}])
def test_a_wrong_setting_is_named(tmp_path, bad):
    folder = copy_game("saved", tmp_path)
    edit(folder, pages={"report": bad})
    assert "pages.report must be false" in problems(folder)


def test_its_words_are_in_every_language_the_kit_has():
    from tools import kit_translations as tool
    text = read(build.RUNTIME, "report.js")
    english = tool.words(text, "en")
    for code in tool.languages():
        assert set(tool.inherited(text, code, lambda c: tool.words(text, c))) == set(english), code
