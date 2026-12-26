import os
import shutil

import pytest

from edugame import icons
from edugame import project as projects

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GOOD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" '
        'fill="#c2410c"/><circle cx="32" cy="32" r="12" fill="#fbbf24"/></svg>')


def test_a_good_icon_has_no_notes():
    assert icons.check_svg(GOOD) == []


def test_no_background_square():
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="29" fill="#2d5d8a"/></svg>'
    notes = icons.check_svg(svg)
    assert any("no background square" in n for n in notes)


def test_dark_square_needs_an_edge():
    dark = GOOD.replace("#c2410c", "#15151f")
    assert any("hard to see on dark pages" in n for n in icons.check_svg(dark))
    edged = dark.replace('<rect width="64" height="64" rx="14"',
                         '<rect x="1" y="1" width="62" height="62" rx="13" stroke="#6b6b80" stroke-width="2"')
    assert icons.check_svg(edged) == []


def test_light_square_needs_an_edge():
    light = GOOD.replace("#c2410c", "#f4f4f5")
    assert any("hard to see on light pages" in n for n in icons.check_svg(light))


GRADIENT = ('<linearGradient id="g"><stop stop-color="%s"/><stop offset="1" style="stop-color:%s"/></linearGradient>'
            '<radialGradient id="h" href="#g"/>')


def test_any_style_is_fine():
    """Gradients, blurs, and masks have no notes, in icons or in wide pictures, inside <defs> or not."""
    blur = '<filter id="b"><feGaussianBlur stdDeviation="2"/></filter><mask id="m"><rect width="64" height="64"/></mask>'
    for defs in ("<defs>%s</defs>", "%s"):
        svg = GOOD.replace("<rect", defs % (GRADIENT % ("#c2410c", "#b45309") + blur) + "<rect", 1)
        svg = svg.replace('fill="#c2410c"', 'fill="url(#h)"').replace("<circle", '<circle filter="url(#b)" mask="url(#m)"')
        assert icons.check_svg(svg) == []
        assert icons.check_wide(svg.replace("0 0 64 64", "0 0 160 90", 1), "wide.svg") == []


def test_a_gradient_square_counts_by_its_worst_part():
    svg = GOOD.replace("<rect", "<defs>%s</defs><rect" % (GRADIENT % ("#c2410c", "#ffffff")), 1).replace('fill="#c2410c"', 'fill="url(#g)"')
    notes = icons.check_svg(svg)
    assert len(notes) == 1 and "(#ffffff) is hard to see on light pages" in notes[0]


def test_text_and_outside_links():
    svg = GOOD.replace("</svg>", '<text x="10" y="10">A</text><image href="https://example.org/a.png"/></svg>')
    notes = icons.check_svg(svg)
    assert any("<text>" in n for n in notes)
    assert any("another server" in n for n in notes)
    assert any("<image>" in n for n in notes)


def test_not_square_and_corners():
    notes = icons.check_svg(GOOD.replace('viewBox="0 0 64 64"', 'viewBox="0 0 64 48"'))
    assert any("isn't square" in n for n in notes)
    notes = icons.check_svg(GOOD.replace('rx="14"', 'rx="2"'))
    assert any("corners" in n for n in notes)


def test_unreadable_file():
    assert icons.check_svg("not svg")[0].startswith("icon.svg isn't")


@pytest.mark.parametrize("folder", ["edugame/templates/saved", "edugame/templates/scored",
                                    "examples/number-hunt", "examples/memory-match", "examples/quick-sums"])
def test_the_kits_own_icons_follow_the_guide(folder):
    assert icons.check(projects.load(os.path.join(ROOT, folder))) == []


def test_shapes():
    assert 'viewBox="0 0 160 90"' in icons.wide_svg(GOOD)
    assert icons.tile_colour(GOOD) == "#c2410c"


def test_make(tmp_path):
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    written, pngs = icons.make(p, str(tmp_path), pngs=False)
    names = sorted(os.path.basename(w) for w in written)
    assert names == ["icon-wide.svg", "icon.svg"] and not pngs


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="needs rsvg-convert")
def test_make_pngs(tmp_path):
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    written, pngs = icons.make(p, str(tmp_path))
    assert pngs and os.path.isfile(str(tmp_path / "icon-180.png")) and os.path.isfile(str(tmp_path / "icon-wide-960x540.png"))
    with open(str(tmp_path / "icon-48.png"), "rb") as f:
        assert f.read(8) == b"\x89PNG\r\n\x1a\n"
    assert icons.png_bytes(GOOD, 48)[:4] == b"\x89PNG"


def test_zip_for_a_release(tmp_path):
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    written, _ = icons.make(p, str(tmp_path / "icons"), pngs=False)
    path = icons.write_zip(p, written, str(tmp_path))
    import zipfile
    assert os.path.basename(path) == "number-hunt-1.0.0-icons.zip"
    assert sorted(zipfile.ZipFile(path).namelist()) == ["icon-wide.svg", "icon.svg"]


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="needs rsvg-convert")
def test_zips_carry_rachels_png(tmp_path):
    from edugame import build
    import zipfile
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    z = zipfile.ZipFile(build.build_zip(p, str(tmp_path)))
    assert z.read("rachel-icon.png")[:4] == b"\x89PNG"
    page = z.read("rachel-index.php").decode()
    assert 'src="<?php echo $dir ?>/rachel-icon.png" width="96" height="96"' in page


def test_rachel_page_without_a_png():
    from edugame import platforms
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    assert 'src="<?php echo $dir ?>/icon.svg" width="96" height="96"' in platforms.rachel_index(p)


def test_site_favicons(tmp_path):
    from edugame import pages
    p = projects.load(os.path.join(ROOT, "examples/number-hunt"))
    site = tmp_path / "site"
    pages.build_pages(p, str(site))
    front = (site / "index.html").read_text()   # the game itself (not a full-screen game)
    assert '<link rel="icon" href="favicon.svg" type="image/svg+xml">' in front
    assert (site / "favicon.svg").is_file()
    if shutil.which("rsvg-convert"):
        assert (site / "apple-touch-icon.png").is_file() and 'rel="apple-touch-icon" href="apple-touch-icon.png"' in front


WIDE = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180"><rect width="320" height="180" fill="%s"/></svg>'


def with_wide_pictures(tmp_path, **more):
    """Number Hunt with a wide picture for the game and for one of its two packages."""
    import json
    folder = tmp_path / "game"
    shutil.copytree(os.path.join(ROOT, "examples/number-hunt"), str(folder))
    (folder / "art").mkdir()
    (folder / "art" / "wide.svg").write_text(WIDE % "#111111", encoding="utf-8")
    (folder / "art" / "one.svg").write_text(WIDE % "#222222", encoding="utf-8")
    data = json.loads((folder / "edugame.json").read_text(encoding="utf-8"))
    data["icon_wide"] = "art/wide.svg"
    data["packages"] = [{"id": "one", "icon_wide": "art/one.svg"}, {"id": "two"}]
    data.update(more)
    (folder / "edugame.json").write_text(json.dumps(data), encoding="utf-8")
    return str(folder)


def test_a_games_own_wide_pictures(tmp_path):
    p = projects.load(with_wide_pictures(tmp_path))
    out = tmp_path / "icons"
    written, _ = icons.make(p, str(out), pngs=False)
    assert sorted(os.path.basename(w) for w in written) == ["icon-wide-one.svg", "icon-wide.svg", "icon.svg"]
    assert "#111111" in (out / "icon-wide.svg").read_text(encoding="utf-8")
    assert "#222222" in (out / "icon-wide-one.svg").read_text(encoding="utf-8")
    assert icons.check(p) == []


@pytest.mark.skipif(not shutil.which("rsvg-convert"), reason="needs rsvg-convert")
def test_a_packages_wide_pngs(tmp_path):
    icons.make(projects.load(with_wide_pictures(tmp_path)), str(tmp_path / "icons"))
    for name in ("icon-wide-480x270.png", "icon-wide-one-480x270.png", "icon-wide-one-960x540.png"):
        assert os.path.isfile(str(tmp_path / "icons" / name)), name


def test_wide_pictures_are_never_shipped(tmp_path):
    p = projects.load(with_wide_pictures(tmp_path))
    for one in (p, p.variant("one"), p.variant("two")):
        assert not [f for f in one.files() if f.startswith("art/")]


def test_wide_pictures_that_wont_do(tmp_path):
    folder = with_wide_pictures(tmp_path, icon_wide="art/none.svg")
    with pytest.raises(projects.ProjectError) as e:
        projects.load(folder)
    assert "icon_wide: art/none.svg isn't in the game folder." in str(e.value)
    assert "isn't 16:9" in icons.check_wide(GOOD, "wide.svg")[0]
    assert "uses <text>" in icons.check_wide(WIDE.replace("</svg>", "<text>Hi</text></svg>") % "#111111", "wide.svg")[0]
