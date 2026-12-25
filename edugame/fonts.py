"""Small fonts for the scripts a game shows: each holds only the characters the game's text uses.

    pip install fonttools brotli
    edugame fonts my-game --font NotoSansJP-Regular.otf --languages ja
    edugame fonts my-game --font NotoSansArabic-Regular.ttf --languages ar,ur --name arabic
    edugame fonts my-game --font NotoSansJP-Regular.otf --text "maps/*/settings.js"     (text outside lang/ too)
    edugame fonts my-game --title LilitaOne-Regular.ttf --family "My game title"      (the bold look's title font)
    edugame fonts my-game --check                                                     (for the Build workflow)

Phones and computers without a script's font show its words as empty boxes. A whole font is megabytes (a Japanese
one is 5 MB); cut to the characters the game uses it's a few KB. This writes `fonts/<name>.woff2` and
`fonts/fonts.css` (an @font-face for each, with its unicode-range: link it from index.html, and put its family
before the usual ones, like `font-family: "Game Japanese", system-ui, sans-serif`). The fonts list is kept in
`fonts/fonts.json`, so `--check` can tell when the text has characters a font doesn't have yet. Run it again after
changing the words. The font's licence (Noto fonts: SIL Open Font License) goes in the folder too: put its OFL.txt
in fonts/.

**A title font** (`--title`, docs/LOOK.md) is one font for the headings, the question, and the big buttons, in the game's
Latin letters: every one its languages use, and the rest of the usual accented ones the font has, so a new word rarely
needs it made again. Letters the words use and the font lacks are put together from its own (the ō of Kantō: its o with a
bar), when it's a TrueType font (.ttf). It gets a name of the game's (`--family`): the Open Font License keeps a font's own name for the original.

Singe Maps did this first for its maps' names in Japanese, Korean and Chinese (tools/cjk_fonts.py): one font per
language, since the same character is drawn differently in Japan, Korea, Taiwan and China.
"""
import glob
import io
import json
import os
import re
import unicodedata

SKIP_BELOW = 0x0250       # Latin, and Latin-1's accents: every device has these


def characters(project, languages=None, extra=(), below=SKIP_BELOW):
    """The characters a game's text uses: its lang/ files (and content translations) in these languages, and the
    files matched by `extra` (patterns in the game's folder). Those under `below` are left out."""
    from .review import sources
    codes = languages or project.languages
    chars = set()

    def take(value):
        if isinstance(value, dict):
            for k, v in value.items():
                if not str(k).startswith("_"):
                    take(v)
        elif isinstance(value, list):
            for v in value:
                take(v)
        elif isinstance(value, str):
            chars.update(value)

    for folder, _english in sources(project):
        for code in codes:
            path = os.path.join(project.folder, folder, code + ".json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    take(json.load(f))
    for pattern in extra:
        for path in glob.glob(os.path.join(project.folder, pattern), recursive=True):
            with open(path, encoding="utf-8", errors="replace") as f:
                chars.update(f.read())
    return {c for c in chars if ord(c) >= below and not c.isspace()}


def ranges(codepoints):
    """unicode-range text: U+4E00-4E0A,U+4E2D ..."""
    cps = sorted(codepoints)
    out, start = [], None
    for i, cp in enumerate(cps):
        if start is None:
            start = cp
        if i == len(cps) - 1 or cps[i + 1] != cp + 1:
            out.append("U+%04X" % start if start == cp else "U+%04X-%04X" % (start, cp))
            start = None
    return ",".join(out)


def family_of(name):
    return "Game " + " ".join(w.capitalize() for w in re.split(r"[-_ ]+", name) if w)


def make(project, font_path, name=None, languages=None, extra=(), out="fonts"):
    """Cuts one font to the game's characters. Returns (file written, characters in it, characters it lacks)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    name = name or (languages[0] if languages and len(languages) == 1 else
                    re.sub(r"-?(Regular|Bold)?\.(otf|ttf|woff2?)$", "", os.path.basename(font_path)).lower())
    font = TTFont(font_path)
    cmap = font.getBestCmap()
    wanted = characters(project, languages, extra)
    have = sorted(ord(c) for c in wanted if ord(c) in cmap)
    lacks = sorted(c for c in wanted if ord(c) not in cmap)
    if not have:
        return None, [], lacks
    options = subset.Options()
    options.flavor = "woff2"
    options.name_IDs = ["*"]             # keeps the copyright and licence (the OFL asks for it)
    options.name_languages = ["*"]
    sub = subset.Subsetter(options)
    sub.populate(unicodes=have)
    sub.subset(font)
    folder = os.path.join(project.folder, out)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".woff2")
    font.flavor = "woff2"
    font.save(path)
    _remember(folder, name, {"source": os.path.basename(font_path), "languages": languages or [],
                             "text": list(extra), "codepoints": have,
                             "seen": sorted(ord(c) for c in wanted)})   # every character the text had then
    return path, [chr(c) for c in have], lacks


# ------------------------------------------------------------------ a title font

#: Letters a title font covers: what the game's words use of Latin, Greek and Cyrillic, and all of these.
TITLE_BELOW = 0x0530
TITLE_ALWAYS = [chr(c) for c in range(0x20, 0x180) if not 0x7F <= c < 0xA0] + list("\u2013\u2014\u2018\u2019\u201c\u201d\u2026\u00b7")
#: A combining mark, and the characters that have its shape on their own, for letters put together from a font's parts.
MARKS = {"\u0300": "`\u02cb", "\u0301": "\u00b4\u02ca", "\u0302": "\u02c6^", "\u0303": "\u02dc~", "\u0304": "", "\u0306": "\u02d8",
         "\u0307": "\u02d9", "\u0308": "\u00a8", "\u030a": "\u02da\u00b0", "\u030c": "\u02c7", "\u0323": ".", "\u0326": ",", "\u0327": "\u00b8"}
BELOW = "\u0323\u0326\u0327"
#: Letters whose mark isn't the one Unicode takes them apart into: a comma below, not a cedilla. The last ones have a shape of
#: their own (the caron of \u010f is like an apostrophe), so a font without them is better left to the device's.
COMMA_BELOW = "\u0122\u0136\u0137\u013b\u013c\u0145\u0146\u0156\u0157"
NOT_MADE = "\u0123\u010f\u0165\u013d\u013e"


def _add_letters(font, wanted):
    """Puts together the letters of `wanted` that a TrueType font lacks from ones it has: a base letter and a mark. Returns
    the letters added. A macron is drawn as a bar and a breve as a curve; any other mark is the font's own."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    cmap, glyf, hmtx, glyphs = font.getBestCmap(), font["glyf"], font["hmtx"], font.getGlyphSet()

    def box(name):
        g = glyf[name]
        g.recalcBounds(glyf)
        return (g.xMin, g.yMin, g.xMax, g.yMax) if g.numberOfContours else None

    def draw(name, pen, dx=0, dy=0):
        rec = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(rec)
        rec.replay(TransformPen(pen, (1, 0, 0, 1, dx, dy)))

    def height(letters):
        """How high the font's own marks reach over a small (or a capital) letter."""
        tops = [box(cmap[ord(c)]) for c in letters if ord(c) in cmap]
        return tops[0][3] if tops and tops[0] else None

    em = font["head"].unitsPerEm
    new = {}
    for letter in sorted(wanted):
        parts = unicodedata.normalize("NFD", letter)
        if ord(letter) in cmap or len(parts) != 2 or parts[1] not in MARKS or letter in NOT_MADE:
            continue
        base, mark = parts[0], "\u0326" if letter in COMMA_BELOW else parts[1]
        if base == "i" and mark not in BELOW and 0x131 in cmap:
            base = "\u0131"                                # (no dot under a mark)
        shape = next((c for c in MARKS[mark] if ord(c) in cmap and box(cmap[ord(c)])), None)
        if ord(base) not in cmap or (mark not in "\u0304\u0306" and not shape) or not box(cmap[ord(base)]):
            continue
        b, pen = cmap[ord(base)], TTGlyphPen(None)
        x0, y0, x1, y1 = box(b)
        top = height("\u00d6\u00c9" if base.isupper() else "\u00f6\u00e9") or y1 + em * 0.2
        draw(b, pen)
        if mark == "\u0304":
            w, h = min(em * 0.3, (x1 - x0) * 0.62), em * 0.088
            y = max(top - h, y1 + em * 0.04)
            xa, xb, lean = (x0 + x1 - w) / 2, (x0 + x1 + w) / 2, em * 0.006
            pen.moveTo((round(xa), round(y)))
            for x, up in ((xa + lean, y + h), (xb - lean, y + h), (xb, y)):
                pen.lineTo((round(x), round(up)))
            pen.closePath()
        elif mark == "\u0306" and not shape:
            w, h, thick = min(em * 0.34, (x1 - x0) * 0.75), em * 0.15, em * 0.075
            y = max(top - h, y1 + em * 0.03) + h
            xa, xm, xb = (x0 + x1 - w) / 2, (x0 + x1) / 2, (x0 + x1 + w) / 2
            pen.moveTo((round(xa), round(y)))
            pen.lineTo((round(xa + thick), round(y)))
            pen.qCurveTo((round(xm), round(y - 2 * (h - thick))), (round(xb - thick), round(y)))
            pen.lineTo((round(xb), round(y)))
            pen.qCurveTo((round(xm), round(y - 2 * h)), (round(xa), round(y)))
            pen.closePath()
        else:
            m = cmap[ord(shape)]
            mx0, my0, mx1, my1 = box(m)
            dx = (x0 + x1) / 2 - (mx0 + mx1) / 2
            dy = min(y0, 0) - my1 - em * 0.025 if mark in BELOW else max(top - my1, y1 + em * 0.025 - my0)
            draw(m, pen, round(dx), round(dy))
        new[letter] = (pen.glyph(), hmtx[b][0])
    order = font.getGlyphOrder()
    for letter, (glyph, width) in new.items():
        name = "uni%04X" % ord(letter)
        order.append(name)
        glyf.glyphs[name] = glyph
        glyph.recalcBounds(glyf)
        hmtx.metrics[name] = (width, glyph.xMin)
        for table in font["cmap"].tables:
            if table.isUnicode():
                table.cmap[ord(letter)] = name
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    return sorted(new)


def make_title(project, font_path, family=None, name="title", extra=(), out="fonts"):
    """The bold look's title font: font_path cut to Latin and the letters the game's words use, with the ones it lacks put
    together where it can be, and named `family`. Returns (file written, letters added, letters it doesn't have)."""
    from fontTools import subset
    from fontTools.ttLib import TTFont
    family = family or project.title + " title"
    family = " ".join(re.sub(r"[^A-Za-z0-9 _-]+", " ", family).split())[:60] or "Game title"
    font = TTFont(font_path)
    if "fvar" in font:                                         # a variable font: its bold (or the nearest it has)
        from fontTools.varLib import instancer
        font = instancer.instantiateVariableFont(font, {
            a.axisTag: max(a.minValue, min(a.maxValue, 700)) if a.axisTag == "wght" else a.defaultValue for a in font["fvar"].axes})
    used = characters(project, None, extra, below=0x21)
    letters = {c for c in used if ord(c) < TITLE_BELOW}
    wanted = letters | {c for c in used if 0x2010 <= ord(c) < 0x2E80} | set(TITLE_ALWAYS)
    added = _add_letters(font, letters) if "glyf" in font else []
    for table in font["cmap"].tables:
        if table.isUnicode() and 0x20 in table.cmap:
            table.cmap.setdefault(0xA0, table.cmap[0x20])      # a no-break space
    for record in font["name"].names:
        if record.nameID in (1, 3, 4, 6, 16):
            record.string = (family.replace(" ", "") if record.nameID == 6 else family).encode(record.getEncoding())
    have = font.getBestCmap()
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern", "liga", "mark", "mkmk", "ccmp", "locl"]
    options.name_IDs = [0, 1, 2, 4, 5, 6, 13, 14]              # (the copyright and the licence stay in the font)
    options.notdef_outline = True
    sub = subset.Subsetter(options)
    codepoints = sorted(ord(c) for c in wanted if ord(c) in have)
    sub.populate(unicodes=codepoints)
    sub.subset(font)
    folder = os.path.join(project.folder, out)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".woff2")
    font.flavor = "woff2"
    font.save(path)
    _remember(folder, name, {"source": os.path.basename(font_path), "languages": [], "text": list(extra), "title": family,
                             "codepoints": codepoints, "seen": sorted(ord(c) for c in letters)})
    return path, added, sorted(c for c in letters if ord(c) not in have)


def _remember(folder, name, entry):
    listing = os.path.join(folder, "fonts.json")
    data = {}
    if os.path.exists(listing):
        with open(listing, encoding="utf-8") as f:
            data = json.load(f)
    data[name] = entry
    with open(listing, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    if entry.get("title") and all(e.get("title") for e in data.values()):
        return          # (a title font needs no fonts.css: the bold look names it from edugame.json)
    css = io.StringIO()
    css.write("/* Made by edugame fonts (don't edit): fonts cut to the characters the game uses. */\n")
    for n in sorted(n for n in data if not data[n].get("title")):
        css.write('@font-face { font-family: "%s"; src: url("%s.woff2") format("woff2"); unicode-range: %s; '
                  'font-display: swap; }\n' % (family_of(n), n, ranges(data[n]["codepoints"])))
    with open(os.path.join(folder, "fonts.css"), "w", encoding="utf-8") as f:
        f.write(css.getvalue())


def check(project, out="fonts"):
    """[(font, new characters)] for the fonts in fonts/fonts.json: characters the text uses now that weren't there
    when the font was made (run edugame fonts again with the font)."""
    listing = os.path.join(project.folder, out, "fonts.json")
    if not os.path.exists(listing):
        return []
    with open(listing, encoding="utf-8") as f:
        data = json.load(f)
    problems = []
    for name, entry in sorted(data.items()):
        wanted = characters(project, entry.get("languages") or None, entry.get("text") or (),
                            below=0x21 if entry.get("title") else SKIP_BELOW)
        if entry.get("title"):
            wanted = {c for c in wanted if ord(c) < TITLE_BELOW and ord(c) not in entry["codepoints"]}
        seen = set(entry.get("seen") or entry["codepoints"])
        missing = sorted(c for c in wanted if ord(c) not in seen)
        if missing:
            problems.append((name, missing))
    return problems
