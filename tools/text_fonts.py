#!/usr/bin/env python3
"""Make the kit's reading fonts (edugame/runtime/fonts/; docs/FONTS.md), cut to the letters games need.

    pip install fonttools brotli
    python3 tools/text_fonts.py FOLDER

FOLDER has these files (all SIL Open Font License 1.1), from github.com/google/fonts, ofl/<name>/:
    AtkinsonHyperlegibleNext[wght].ttf, AtkinsonHyperlegibleMono[wght].ttf, Andika-Regular.ttf, Andika-Bold.ttf

Each font has two weights (400 and 700), and each weight two files: "basic" (English, French, Spanish, Portuguese, and
most of western Europe) and "more" (other Latin letters, with Andika's for African languages and Vietnamese). A build
puts only the files a game's words need in its zips (edugame/textfonts.py).

They get names of the kit's: Andika's licence keeps its name for the original, and a cut font is a changed one. Their
copyright and licence stay in their name tables, and edugame/runtime/fonts/OFL.txt goes with them. Symbols (check marks,
arrows, sharps, and flats) are left out on purpose: they come from a symbol font, so they look the same beside any font.
Prints what each file holds, and writes the same list to edugame/runtime/fonts/fonts.json.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "edugame", "runtime", "fonts")
sys.path.insert(0, ROOT)

# name: (family, {weight: (file, place on the weight axis or None)})
FONTS = {
    "atkinson": ("EduGame Text", {400: ("AtkinsonHyperlegibleNext[wght].ttf", 400), 700: ("AtkinsonHyperlegibleNext[wght].ttf", 700)}),
    "mono": ("EduGame Mono", {400: ("AtkinsonHyperlegibleMono[wght].ttf", 400), 700: ("AtkinsonHyperlegibleMono[wght].ttf", 700)}),
    "andika": ("EduGame Reader", {400: ("Andika-Regular.ttf", None), 700: ("Andika-Bold.ttf", None)}),
}


def span(*pairs):
    return {c for a, b in pairs for c in range(a, b + 1)}


PARTS = {
    "basic": span((0x20, 0x7E), (0xA0, 0xFF), (0x131, 0x131), (0x152, 0x153), (0x178, 0x178), (0x2C6, 0x2C6), (0x2DA, 0x2DA), (0x2DC, 0x2DC),
                  (0x2009, 0x2009), (0x2013, 0x2014), (0x2018, 0x201A), (0x201C, 0x201E), (0x2020, 0x2022), (0x2026, 0x2026),
                  (0x202F, 0x202F), (0x2030, 0x2030), (0x2032, 0x2033), (0x2039, 0x203A), (0x2044, 0x2044), (0x20AC, 0x20AC),
                  (0x2212, 0x2212)),
    "more": span((0x100, 0x24F), (0x250, 0x2FF), (0x300, 0x36F), (0x1E00, 0x1EFF), (0x2010, 0x2011), (0xA78B, 0xA78C), (0xA7AA, 0xA7AE)),
}
PARTS["more"] -= PARTS["basic"]
FEATURES = ["ccmp", "locl", "mark", "mkmk", "kern", "tnum", "liga"]


def main(folder):
    from fontTools import subset
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer
    from edugame.fonts import ranges
    os.makedirs(OUT, exist_ok=True)
    held = {}
    for name, (family, weights) in FONTS.items():
        held[name] = {"family": family, "parts": {}}
        for part, wanted in PARTS.items():
            for weight, (source, place) in weights.items():
                font = TTFont(os.path.join(folder, source))
                if place is not None:
                    font = instancer.instantiateVariableFont(font, {"wght": place}, inplace=False)
                have = sorted(c for c in font.getBestCmap() if c in wanted)
                options = subset.Options()
                options.flavor = "woff2"
                options.layout_features = FEATURES
                options.name_IDs = ["*"]             # the copyright and the licence stay (the OFL asks for it)
                options.name_languages = ["*"]
                options.hinting = False
                options.notdef_outline = True
                options.drop_tables += ["DSIG", "Silf", "Sill", "Feat", "Glat", "Gloc", "FFTM"]
                sub = subset.Subsetter(options)
                sub.populate(unicodes=have)
                sub.subset(font)
                style = "Bold" if weight == 700 else "Regular"
                for record in list(font["name"].names):
                    new = {1: family, 2: style, 3: "%s %s %s" % (family, style, part), 4: "%s %s" % (family, style),
                           6: "%s-%s" % (family.replace(" ", ""), style), 16: None, 17: None, 25: None}.get(record.nameID, "")
                    if new is None:
                        font["name"].removeNames(nameID=record.nameID)
                    elif new:
                        font["name"].setName(new, record.nameID, record.platformID, record.platEncID, record.langID)
                if part in held[name]["parts"] and held[name]["parts"][part] != ranges(have):
                    sys.exit("%s: the two weights don't have the same letters (%s)" % (name, part))
                held[name]["parts"][part] = ranges(have)
                path = os.path.join(OUT, "%s-%s-%d.woff2" % (name, part, weight))
                font.flavor = "woff2"
                font.save(path)
                print("%-28s %5.1f KB  %d letters" % (os.path.basename(path), os.path.getsize(path) / 1024.0, len(have)))
    with open(os.path.join(OUT, "fonts.json"), "w", encoding="utf-8") as f:
        json.dump(held, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
