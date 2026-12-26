"""The kit's reading fonts: "fonts" in edugame.json (docs/FONTS.md).

    "fonts": {"text": "atkinson", "mono": true, "credits": ["Besley (Owen Earl)"]}

A game without it uses the device's own font, and nothing here reaches it. With "text", a build adds:

* **the font files** a game's words need, in edugame-fonts/ (runtime/fonts/, made by tools/text_fonts.py), and their licence;
* **a few styles** at the end of edugame.js (runtime/fonts.js): --eg-text-font (and --eg-mono-font) for the game's own CSS,
  used for the page and the kit's own panels.

"atkinson" is Atkinson Hyperlegible Next, except in a language that uses letters it lacks (ɛ ɔ ŋ, or Vietnamese's),
which gets Andika. A language neither has (Arabic, Japanese) keeps the device's font. Which fonts are in use goes in the game's config, so
its About panel can credit them. Standard library only.
"""
import collections
import functools
import json
import os
import re
import unicodedata

RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")
FOLDER = "edugame-fonts"
TEXT = ("atkinson", "andika")
WEIGHTS = (400, 700)
#: A language changes font when more than this part of its letters is missing: Krio's ɛ and ɔ are one letter in ten.
RARE, OTHER_SCRIPT = 0.002, 0.2
#: How each is named in the About panel
CREDITS = {"atkinson": "Atkinson Hyperlegible Next (Braille Institute)", "mono": "Atkinson Hyperlegible Mono (Braille Institute)",
           "andika": "Andika (SIL)", "symbols": "Noto Sans Symbols (Google)"}
SYMBOLS = '"EduGame Symbols"'
DEVICE = 'system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif'
DEVICE_MONO = "ui-monospace,Consolas,Menlo,monospace"


def section(data):
    """edugame.json's "fonts", or {}."""
    fonts = data.get("fonts")
    return fonts if isinstance(fonts, dict) else {}


def is_on(data):
    return bool(section(data).get("text") or section(data).get("mono"))


def check(data, problems):
    if "fonts" not in data:
        return
    fonts = data["fonts"]
    if not isinstance(fonts, dict) or set(fonts) - {"text", "mono", "credits"}:
        problems.append('fonts must be like {"text": "atkinson", "mono": true, "credits": ["Besley (Owen Earl)"]} (docs/FONTS.md).')
        return
    if fonts.get("text", "atkinson") not in TEXT:
        problems.append('fonts.text must be "atkinson" or "andika".')
    if not isinstance(fonts.get("mono", False), bool):
        problems.append("fonts.mono must be true or false.")
    credits = fonts.get("credits", [])
    if not isinstance(credits, list) or not all(isinstance(c, str) and c for c in credits):
        problems.append('fonts.credits must list the game\'s own fonts, like ["Besley (Owen Earl)"].')


@functools.lru_cache(maxsize=1)
def held():
    """fonts.json: {name: {"family", "parts": {"basic": unicode-range, "more": ...}}}"""
    with open(os.path.join(RUNTIME, "fonts", "fonts.json"), encoding="utf-8") as f:
        return json.load(f)


@functools.lru_cache(maxsize=None)
def letters(name, part=None):
    """The characters a font has (in one of its parts)."""
    out = set()
    for p, text in held()[name]["parts"].items():
        if part in (None, p):
            for bit in text.replace("U+", "").split(","):
                a, _, b = bit.partition("-")
                out.update(chr(c) for c in range(int(a, 16), int(b or a, 16) + 1))
    return frozenset(out)


def _text(value):
    """How often each character is in a word, or in words inside lists and objects. Notes (_notes) don't count."""
    if isinstance(value, str):
        return collections.Counter(value)
    out = collections.Counter()
    if isinstance(value, dict):
        value = [v for k, v in value.items() if not str(k).startswith("_") or k == "_names"]
    if isinstance(value, list):
        for v in value:
            out.update(_text(v))
    return out


def text_font(project, code):
    """The font for one language's words: "atkinson", "andika", or None for the device's own."""
    chosen = section(project.data).get("text")
    if not chosen:
        return None
    count = {c: n for c, n in _text(project.strings.get(code, {})).items() if unicodedata.category(c)[0] in "LM"}

    def lacks(font, part):
        """Are more than this part of the language's letters missing? A name or two from elsewhere doesn't count."""
        return sum(n for c, n in count.items() if c not in letters(font)) > sum(count.values()) * part
    if chosen == "atkinson" and not lacks("atkinson", RARE):
        return "atkinson"
    return None if lacks("andika", OTHER_SCRIPT) else "andika"


def choices(project):
    """{language: its font}"""
    return {code: text_font(project, code) for code in project.languages}


def _wanted(project):
    """Every character the build may show: its words, and its content's text."""
    out = set(_text({c: project.strings.get(c, {}) for c in project.languages}))
    for rel in project.files():
        if project.is_content(rel) and rel.endswith((".json", ".html")):
            with open(os.path.join(project.folder, rel), encoding="utf-8", errors="replace") as f:
                text = f.read()
            out.update(text)
            if rel.endswith(".json"):        # (it may have é as \\u00e9)
                out.update(chr(int(m, 16)) for m in re.findall(r"\\u([0-9a-fA-F]{4})", text))
    return out


def used(project):
    """[(font, [its parts])] for this build: the basic letters always, and the others only when something uses them."""
    names = sorted({f for f in choices(project).values() if f}, key=TEXT.index)
    if section(project.data).get("mono"):
        names.append("mono")
    if not names:
        return []
    wanted = _wanted(project)
    return [(name, ["basic"] + (["more"] if wanted & letters(name, "more") else [])) for name in names]


def files(project):
    """{path: bytes}: the font files a build adds, with their licence."""
    out = {}
    for name, parts in used(project):
        for part in parts:
            for weight in WEIGHTS:
                file = "%s-%s-%d.woff2" % (name, part, weight)
                with open(os.path.join(RUNTIME, "fonts", file), "rb") as f:
                    out[FOLDER + "/" + file] = f.read()
    if out:
        with open(os.path.join(RUNTIME, "fonts", "OFL.txt"), "rb") as f:
            out[FOLDER + "/OFL.txt"] = f.read()
    return out


def credits(project):
    """config.fonts, for the About panel: {"all": [fonts], "by_language": {code: [its text font]}}, or None."""
    own = section(project.data).get("credits", [])
    if not is_on(project.data):
        return {"all": list(own)} if own else None
    out = {"all": ([CREDITS["mono"]] if section(project.data).get("mono") else []) + list(own) + [CREDITS["symbols"]]}
    out["by_language"] = {code: [CREDITS[font]] for code, font in choices(project).items() if font}
    return out


def _stack(font):
    return SYMBOLS + "," + ('"%s",' % held()[font]["family"] if font else "") + DEVICE


def css(project):
    """The styles, with "{here}" for the address of edugame.js."""
    out = []
    for name, parts in used(project):
        for part in parts:
            for weight in WEIGHTS:
                out.append('@font-face{font-family:"%s";font-weight:%d;font-display:swap;src:url("{here}%s/%s-%s-%d.woff2") format("woff2");'
                           'unicode-range:%s}' % (held()[name]["family"], weight, FOLDER, name, part, weight, held()[name]["parts"][part]))
    fonts, root = choices(project), []
    first = fonts.get(project.languages[0]) if project.languages else None
    if section(project.data).get("text"):
        root.append("--eg-text-font:" + _stack(first))
    if section(project.data).get("mono"):
        root.append('--eg-mono-font:%s,"%s",%s' % (SYMBOLS, held()["mono"]["family"], DEVICE_MONO))
    out.append(":root{%s}" % ";".join(root))
    if section(project.data).get("text"):
        # (the shortest codes first: :lang(pt) is pt-BR too)
        for code in sorted(fonts, key=lambda c: (len(c), c)):
            if len(set(fonts.values())) > 1:
                out.append("html:lang(%s){--eg-text-font:%s}" % (code, _stack(fonts[code])))
        out.append("body{font-family:var(--eg-text-font)}button,input,select,textarea{font-family:inherit}")
    return "".join(out)


def script(project):
    """What the build adds to edugame.js for this game: "" when it doesn't choose a font."""
    if not is_on(project.data):
        return ""
    with open(os.path.join(RUNTIME, "fonts.js"), encoding="utf-8") as f:
        return "\n" + f.read().replace('"__EDUGAME_FONTS__"', json.dumps(css(project), ensure_ascii=False))
