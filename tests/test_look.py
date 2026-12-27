"""The bold look: "look" in edugame.json (edugame/look.py, docs/LOOK.md)."""
import colorsys
import json
import os
import re

import pytest

from edugame import build, contrast, fonts, look, textfonts
from edugame import project as projects

from .helpers import EXAMPLES, GAMES, ROOT, copy_game

SUMS = os.path.join(EXAMPLES, "quick-sums")


def change(folder, value):
    path = os.path.join(folder, "edugame.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if value is None:
        data.pop("look", None)
    else:
        data["look"] = value
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return folder


def held(project, menu=False):
    """What the build put in the script: {"badge", "css", "faces", ...}."""
    text = look.script(project, menu)
    return json.JSONDecoder().raw_decode(text[text.index("var LOOK = ") + 11:])[0]


def problems(value, folder=SUMS):
    out = []
    look.check({"look": value}, folder, out)
    return out


# ---------------------------------------------------------------- on, or off

def test_a_game_that_doesnt_choose_it_gets_the_helper_as_it_is(tmp_path):
    with open(os.path.join(build.RUNTIME, "edugame.js"), encoding="utf-8") as f:
        helper = f.read()
    for folder in GAMES:
        if folder != SUMS:
            p = projects.load(folder)
            assert build.generated(p)["edugame.js"] == helper + textfonts.script(p), folder
    plain = change(copy_game("quick-sums", tmp_path), {"style": "plain", "mascot": {"waiting": "art/chick-waiting.svg"}})
    p = projects.load(plain)
    assert build.generated(p)["edugame.js"] == helper + textfonts.script(p)
    p = projects.load(change(plain, None))
    assert build.generated(p)["edugame.js"] == helper + textfonts.script(p)
    assert "data-look" not in helper and "EduGame.look" not in helper


def test_the_bold_look_is_added_to_the_helper():
    p = projects.load(SUMS)
    text = build.generated(p)["edugame.js"]
    assert text.startswith(build.helper_js()) and "EduGame.look = {" in text and "__EDUGAME_LOOK__" not in text
    got = held(p)
    assert got["font"] == {"family": "Quick Sums title", "file": "fonts/title.woff2"}
    assert sorted(got["faces"]) == ["right", "waiting", "wrong"] and got["progress"]["most"] == look.MOST
    assert ".eg-paper" in got["css"] and "/*" not in got["css"]
    # The website's menu page only on the website
    assert ".eg-menu-item" not in got["css"] and ".eg-menu-item" in held(p, menu=True)["css"]


def test_the_front_page_follows(tmp_path):
    from edugame import pages
    assert pages.FRONT_LOOK in pages.front_page(projects.load(SUMS))
    assert pages.FRONT_LOOK not in pages.front_page(projects.load(os.path.join(EXAMPLES, "number-hunt")))


def test_the_installed_kit_has_its_files():
    for name in ("look.css", "look-menu.css", "look.js", "pictures/badge.svg", "pictures/badge-big.svg", "pictures/star-on.svg",
                 "pictures/star-off.svg"):
        assert os.path.isfile(os.path.join(build.RUNTIME, name)), name
    with open(os.path.join(ROOT, "pyproject.toml"), encoding="utf-8") as f:
        assert '"runtime/pictures/*"' in f.read()


# ---------------------------------------------------------------- edugame.json

@pytest.mark.parametrize("value, says", [
    ("bold", "needs a style"),
    ({}, "needs a style"),
    ({"style": "shiny"}, "needs a style"),
    ({"style": "bold", "colours": {}}, "'colours'"),
    ({"style": "bold", "colors": {"page": "#123456"}}, "look.colors must be"),
    ({"style": "bold", "colors": {"light": {"pages": "#123456"}}}, "'pages'"),
    ({"style": "bold", "colors": {"light": {"page": "blueish"}}}, "look.colors.light.page"),
    ({"style": "bold", "colors": {"dark": {"next": ["#fff", "gold"]}}}, "look.colors.dark.next"),
    ({"style": "bold", "colors": {"dark": {"next": "#ffcc00 50%"}}}, "look.colors.dark.next"),
    ({"style": "bold", "title_font": "fonts/title.woff2"}, "look.title_font must be"),
    ({"style": "bold", "title_font": {"file": "../title.woff2", "family": "Title"}}, "look.title_font must be"),
    ({"style": "bold", "title_font": {"file": "fonts/title.woff2", "family": 'A"B'}}, "look.title_font must be"),
    ({"style": "bold", "title_font": {"file": "fonts/none.woff2", "family": "Title"}}, "isn't in the game folder"),
    ({"style": "bold", "progress": {"on": "art/egg.svg"}}, "look.progress must be"),
    ({"style": "bold", "progress": {"on": "art/egg.svg", "off": "art/none.svg"}}, "look.progress.off"),
    ({"style": "bold", "progress": {"on": "art/egg.svg", "off": "art/egg.svg", "most": 0}}, "look.progress.most"),
    ({"style": "bold", "mascot": {"right": "art/chick-right.svg"}}, '"waiting"'),
    ({"style": "bold", "mascot": {"waiting": "art/chick-waiting.svg", "asleep": "art/egg.svg"}}, "look.mascot must name"),
    ({"style": "bold", "mascot": {"waiting": "/etc/face.svg"}}, "look.mascot.waiting must be a picture"),
    ({"style": "bold", "mascot": {"waiting": "game.js"}}, "look.mascot.waiting must be a picture"),
    ({"style": "bold", "badge": {"small": "art/egg.svg"}}, "look.badge must be"),
])
def test_mistakes_are_named(value, says):
    got = problems(value)
    assert len(got) == 1 and says in got[0], got


def test_what_works(tmp_path):
    assert problems({"style": "plain"}) == [] == problems({"style": "bold"})
    assert problems({"style": "bold", "colors": {"light": {"page": "#1f4e79", "next": "#fbbf24", "tint": "rgba(0,0,0,.1)"},
                                                 "dark": {"done": ["#17694f", "#0f5440 55%", "#0a4131"]}},
                     "progress": {"on": "art/hatched.svg", "off": "art/egg.svg", "most": 10},
                     "badge": {"small": "art/egg.svg", "big": "art/hatched.svg"}}) == []
    folder = change(copy_game("quick-sums", tmp_path), {"style": "loud"})
    with pytest.raises(projects.ProjectError, match="look needs a style"):
        projects.load(folder)


# ---------------------------------------------------------------- the colours

def test_the_colours_can_be_read_whatever_the_games_color():
    class Game(object):
        data = {"look": {"style": "bold"}}
    for hue in range(0, 360, 15):
        for light in (0.08, 0.3, 0.5, 0.7, 0.92):
            for full in (0.1, 0.6, 1.0):
                rgb = colorsys.hls_to_rgb(hue / 360.0, light, full)
                Game.color = "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in rgb)
                assert look.notes(Game) == [], Game.color


def test_the_games_own_colours_win_and_the_rest_follow():
    given = {"light": {"page": "#7a1f3d", "next": "#c0e060"}, "dark": {"ink": "#ffffff"}}
    got = look.palette({"colors": given}, "#1e6b46")
    assert got["light"]["page"] == "#7a1f3d" and got["dark"]["ink"] == "#ffffff"
    assert len(got["light"]["next"]) == 3 and got["dark"]["next"] == got["light"]["next"]      # one colour: a gentle gradient
    assert set(got["light"]) == set(got["dark"]) == set(look.FLAT + look.GRADIENTS)
    assert got["light"]["paper"] != look.palette({}, "#1e6b46")["light"]["paper"]
    css = look.rules({"look": {"style": "bold", "colors": given}}, "#1e6b46")
    assert "--eg-page:#7a1f3d" in css and ':root[data-theme="dark"]{color-scheme:dark;' in css


def test_a_colour_that_cant_be_read_is_noted(tmp_path):
    folder = change(copy_game("quick-sums", tmp_path), {"style": "bold", "colors": {"light": {"on_next": "#fff3d0"}}})
    notes = contrast.check_project(projects.load(folder))
    assert [n[0] for n in notes] == ["light", "dark"] and notes[0][2].startswith("on_next (#fff3d0) as text on next")
    # (the dark theme's follows the light one's, unless the game says otherwise)
    assert contrast.check_project(projects.load(SUMS)) == []


def test_every_variable_the_styles_use_is_there():
    p = projects.load(SUMS)
    with open(os.path.join(SUMS, "style.css"), encoding="utf-8") as f:
        css = held(p, menu=True)["css"] + f.read()
    used = {m for m in re.findall(r"var\((--eg-[\w-]+)\)", css)}
    made = set(re.findall(r"(--eg-[\w-]+):", look.rules(p.data, p.color)))
    assert used - made - {"--eg-badge"} <= set(contrast.KIT["light"]), used - made      # (or it's one of the kit's own)


def test_no_button_is_in_the_title_font():
    """docs/LOOK.md, "Buttons": they're in the font for reading. (.eg-menu-name and .name are a lesson's name on its card: a title.)"""
    with open(os.path.join(ROOT, "edugame", "pages.py"), encoding="utf-8") as f:
        styles = [f.read()]
    for name in ("look.css", "look-menu.css"):
        with open(os.path.join(ROOT, "edugame", "runtime", name), encoding="utf-8") as f:
            styles.append(f.read())
    rules = [(who.strip(), what) for css in styles for who, what in re.findall(r"([^{}]+)\{([^{}]*)\}", css)]
    buttons = [(who, what) for who, what in rules if re.search(r"button|eg-next|eg-primary|\.play\b", who)]
    assert len(buttons) > 15
    assert [who for who, what in buttons if "--eg-title-font" in what] == []


def test_a_gradient_counts_by_its_worst_part():
    css = "body { background: #ffffff; } .go { background: linear-gradient(180deg, #104070, %s 60%%); color: #ffffff; }"
    assert contrast.check_css(css % "#0a2a4a") == []
    notes = contrast.check_css(css % "#ffd060")
    assert notes and all(n[1] == ".go" and "#ffd060" in n[2] for n in notes), notes
    # through a variable; and a see-through pattern isn't one
    assert contrast.check_css(":root { --g: linear-gradient(#ffd060, #ffe090); } .go { background: var(--g); color: #ffffff; }")
    assert contrast.Theme("light", {}).gradient("linear-gradient(transparent, #000000)") is None


# ---------------------------------------------------------------- the pictures

def test_faces_share_their_drawing():
    got = held(projects.load(SUMS))
    for mood in ("waiting", "right", "wrong"):
        text = "".join(got["parts"][k] for k in got["faces"][mood])
        with open(os.path.join(SUMS, "art", "chick-%s.svg" % mood), encoding="utf-8") as f:
            assert text == look._svg(f.read())
    assert len(got["parts"]) == len(set(got["parts"]))


def test_an_svg_is_made_small_but_kept_whole():
    text = look._svg('<?xml version="1.0"?>\n<!-- a face -->\n<svg xmlns="http://www.w3.org/2000/svg" id="page">\n  <title>Face</title>\n'
                     '  <defs><linearGradient id="g"/></defs>\n  <path id="nose" fill="url(#g)" d="M0 0"/>\n</svg>\n')
    assert text == ('<svg xmlns="http://www.w3.org/2000/svg"><defs><linearGradient id="g"/></defs>'
                    '<path fill="url(#g)" d="M0 0"/></svg>')


def test_any_picture_can_be_one(tmp_path):
    folder = copy_game("quick-sums", tmp_path)
    with open(os.path.join(folder, "art", "face.png"), "wb") as f:
        f.write(b"\x89PNG not really")
    change(folder, {"style": "bold", "mascot": {"waiting": "art/face.png"}})
    got = held(projects.load(folder))
    assert got["faces"]["waiting"].startswith("data:image/png;base64,") and got["parts"] == []
    assert got["font"] is None and got["badge"]["small"].startswith("<svg") and got["progress"]["on"].startswith("<svg")


# ---------------------------------------------------------------- the title font

def tiny_font(path):
    """A font with square letters: a, e, s, S, the space, and the acute accent."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    def square(size, up=0):
        pen = TTGlyphPen(None)
        if size:
            pen.moveTo((50, up)); pen.lineTo((50, up + size)); pen.lineTo((50 + size, up + size)); pen.lineTo((50 + size, up))
            pen.closePath()
        return pen.glyph()
    names = {"space": 0x20, "a": ord("a"), "e": ord("e"), "s": ord("s"), "S": ord("S"), "acute": 0xB4}
    order = [".notdef"] + list(names)
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({code: name for name, code in names.items()})
    fb.setupGlyf({n: square(0 if n in ("space", ".notdef") else 150 if n == "acute" else 700 if n == "S" else 500,
                            550 if n == "acute" else 0) for n in order})
    fb.setupHorizontalMetrics({n: (600, 50) for n in order})
    fb.setupHorizontalHeader(ascent=900, descent=-200)
    fb.setupNameTable({"familyName": "Tiny", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=900, sTypoDescender=-200)
    fb.setupPost()
    fb.save(path)


def test_a_title_font_gets_the_letters_it_lacks(tmp_path):
    pytest.importorskip("fontTools")
    pytest.importorskip("brotli")
    from fontTools.ttLib import TTFont
    folder = copy_game("quick-sums", tmp_path)
    tiny = os.path.join(str(tmp_path), "tiny.ttf")
    tiny_font(tiny)
    os.remove(os.path.join(folder, "fonts", "title.woff2"))
    with pytest.raises(projects.ProjectError, match="edugame fonts --title makes one"):
        projects.load(folder)
    written, added, lacks = fonts.make_title(projects.load(folder, making_font=True), tiny, family="Quick Sums title")
    assert written.endswith("title.woff2") and "é" in added and "é" not in lacks and "b" in lacks
    made = TTFont(written)
    assert ord("é") in made.getBestCmap() and made["name"].getDebugName(1) == "Quick Sums title"
    p = projects.load(folder)
    # A language that needs another letter: edugame fonts --check says so
    assert not [c for name, chars in fonts.check(p) for c in chars if c == "é"]
    path = os.path.join(folder, "lang", "fr.json")
    with open(path, encoding="utf-8") as f:
        words = json.load(f)
    words["title"] += " ŵ"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    assert "ŵ" in [c for name, chars in fonts.check(projects.load(folder)) for c in chars]
