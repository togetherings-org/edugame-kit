"""The kit's reading fonts: "fonts" in edugame.json (edugame/textfonts.py, docs/FONTS.md)."""
import json
import os

import pytest

from edugame import build, look, textfonts
from edugame import project as projects

from .helpers import EXAMPLES, copy_game


def game(tmp_path, fonts, words=None, name="memory-match", **data):
    folder = copy_game(name, tmp_path)
    path = os.path.join(folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    d.pop("fonts", None)
    if fonts is not None:
        d["fonts"] = fonts
    d.update(data)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f)
    for code, text in (words or {}).items():
        path = os.path.join(folder, "lang", code + ".json")
        with open(path, encoding="utf-8") as f:
            w = json.load(f)
        w["title"] = text
        with open(path, "w", encoding="utf-8") as f:
            json.dump(w, f)
    return projects.load(folder)


def names(p):
    return sorted(n.split("/")[1] for n in build.generated(p) if n.startswith("edugame-fonts/"))


def test_a_game_that_doesnt_choose_one_has_none(tmp_path):
    p = game(tmp_path, None)
    made = build.generated(p)
    assert names(p) == [] and made["edugame.js"] == build.helper_js() and "fonts" not in p.config()


def test_english_and_french_get_the_basic_letters(tmp_path):
    p = game(tmp_path, {"text": "atkinson"})
    assert names(p) == ["OFL.txt", "atkinson-basic-400.woff2", "atkinson-basic-700.woff2"]
    made = build.generated(p)
    assert "edugame-fonts/atkinson-basic-400.woff2" in made["imsmanifest.xml"]
    assert made["edugame.js"].startswith(build.helper_js()) and "--eg-text-font" in made["edugame.js"][len(build.helper_js()):]
    assert "__EDUGAME_FONTS__" not in made["edugame.js"]
    assert sum(len(v) for k, v in made.items() if k.endswith(".woff2")) < 25 * 1024
    assert b"SIL International" in made["edugame-fonts/OFL.txt"] and b"Atkinson" in made["edugame-fonts/OFL.txt"]


def test_a_language_with_other_letters_gets_andika(tmp_path):
    p = game(tmp_path, {"text": "atkinson"}, {"fr": "Kushɛ, aw di bɔdi? " * 40})
    assert textfonts.choices(p) == {"en": "atkinson", "fr": "andika"}
    assert names(p) == ["OFL.txt", "andika-basic-400.woff2", "andika-basic-700.woff2", "andika-more-400.woff2", "andika-more-700.woff2",
                        "atkinson-basic-400.woff2", "atkinson-basic-700.woff2"]
    css = textfonts.css(p)
    assert 'html:lang(fr){--eg-text-font:"EduGame Symbols","EduGame Reader"' in css
    assert 'html:lang(en){--eg-text-font:"EduGame Symbols","EduGame Text"' in css
    held = p.config()["fonts"]
    assert "Andika" in held["by_language"]["fr"][0] and "Atkinson" in held["by_language"]["en"][0]


def test_a_name_from_elsewhere_doesnt_change_the_font(tmp_path):
    p = game(tmp_path, {"text": "atkinson"}, {"en": "Kant\u014d", "fr": "Kush\u025b"})
    assert textfonts.choices(p) == {"en": "atkinson", "fr": "atkinson"}


def test_more_letters_only_when_something_uses_them(tmp_path):
    p = game(tmp_path, {"text": "atkinson", "mono": True}, {"en": "Łódź"})
    assert "atkinson-more-400.woff2" in names(p) and "mono-more-700.woff2" in names(p)
    assert "--eg-mono-font" in textfonts.css(p) and p.config()["fonts"]["all"][0].startswith("Atkinson Hyperlegible Mono")


def test_a_language_neither_has_keeps_the_devices(tmp_path):
    p = game(tmp_path, {"text": "atkinson"})
    p.strings["fr"] = {"title": "\u0644\u0639\u0628\u0629 \u0627\u0644\u0630\u0627\u0643\u0631\u0629"}
    assert textfonts.choices(p) == {"en": "atkinson", "fr": None}
    assert 'html:lang(fr){--eg-text-font:"EduGame Symbols",system-ui' in textfonts.css(p)
    assert "fr" not in p.config()["fonts"]["by_language"]


def test_only_the_games_own_fonts_credited(tmp_path):
    p = game(tmp_path, {"credits": ["Besley (Owen Earl)"]})
    assert names(p) == [] and p.config()["fonts"] == {"all": ["Besley (Owen Earl)"]}


def test_symbols_are_left_to_the_symbol_font():
    for name in textfonts.held():
        assert not textfonts.letters(name) & set("✓✔✗✘★☆←↑→↓♯♭♮"), name
        assert set("éàçñßœŒ“”’…€") <= textfonts.letters(name, "basic"), name
    assert set("ɛɔŋƐƆŊəẹọṣịụɗƙƴđơưấ\u0301\u0300") <= textfonts.letters("andika")


def test_the_bold_look_uses_it():
    p = projects.load(os.path.join(EXAMPLES, "quick-sums"))
    assert '--eg-body-font:var(--eg-text-font,' in look.rules(p.data, p.color)
    assert '--eg-body-font:system-ui' in look.rules(dict(p.data, fonts={}), p.color)


@pytest.mark.parametrize("value, says", [("atkinson", "fonts must be"), ({"txt": "atkinson"}, "fonts must be"),
                                         ({"text": "comic"}, "fonts.text"), ({"mono": "yes"}, "fonts.mono"),
                                         ({"credits": "Besley"}, "fonts.credits")])
def test_mistakes_are_named(value, says):
    problems = []
    textfonts.check({"fonts": value}, problems)
    assert len(problems) == 1 and says in problems[0]


def test_the_fonts_files_match_their_list():
    fonttools = pytest.importorskip("fontTools.ttLib")
    for name in textfonts.held():
        for part in ("basic", "more"):
            for weight in textfonts.WEIGHTS:
                font = fonttools.TTFont(os.path.join(textfonts.RUNTIME, "fonts", "%s-%s-%d.woff2" % (name, part, weight)))
                assert {chr(c) for c in font.getBestCmap()} == textfonts.letters(name, part)
                assert "Andika" not in str(font["name"].getDebugName(1)) and "Open Font" in font["name"].getDebugName(13)
