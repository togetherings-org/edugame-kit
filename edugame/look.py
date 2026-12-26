"""The bold look: "look" in edugame.json (docs/LOOK.md).

A game without it (or with "style": "plain") uses the kit's plainer style, and nothing here reaches it. With
"style": "bold", the build adds runtime/look.js to the end of edugame.js, with:

* **the colours**, as --eg-* CSS variables for the light and the dark theme. A game can give none (they're worked out
  from its "color"), a few (the rest follow from those), or all of them;
* **the styles**, runtime/look.css (and look-menu.css on the website, for its menu page);
* **the title font**, a file of the game's (edugame fonts --title makes one);
* **the pictures**: progress pictures, the mascot's faces, and the badge. SVGs are written into the script with the parts
  they share kept once, so five faces of one mascot take little more room than one.

notes() checks the colours: every text on what it can be on, at the lightest and the darkest part of a gradient. Standard
library only.
"""
import base64
import json
import os
import re

from . import contrast, textfonts

RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")
STYLES = ("plain", "bold")
#: One colour each. The variable is --eg- and the name with hyphens (on_page: --eg-on-page).
FLAT = ("page", "on_page", "ring", "paper", "ink", "title", "quiet", "edge", "card", "tint", "focus", "head_focus", "head_edge",
        "hover", "on_hover", "on_next", "on_chosen", "done_edge", "tag", "on_tag", "right", "on_right", "wrong", "on_wrong")
#: Gradients: a list of colours from top to bottom, each with a place if it needs one ("#fbbf24 55%"), or one colour.
GRADIENTS = ("plain", "next", "done", "chosen", "head")
#: The mascot's faces. Only "waiting" is needed: the others use the nearest one there is (runtime/look.js).
MOODS = ("waiting", "right", "wrong", "shown", "almost", "won", "lost")
PICTURES = (".svg", ".png", ".webp", ".jpg", ".jpeg", ".gif")
MIME = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif"}
BODY_FONT = 'system-ui,-apple-system,"Segoe UI",Roboto,"Noto Sans",sans-serif'
TITLE_FONT = '"Arial Rounded MT Bold",system-ui,sans-serif'
CREAM, DARK_TEXT = "#fff8ef", "#1d1206"
MOST = 6      # progress pictures: more parts than this get one picture for them all

STOP_RE = re.compile(r"^(#[0-9a-fA-F]{6})(?:\s+(\d{1,3}(?:\.\d+)?%))?$")
FAMILY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _-]{0,59}$")


def section(data):
    """edugame.json's "look", or {}."""
    look = data.get("look")
    return look if isinstance(look, dict) else {}


def is_bold(data):
    return section(data).get("style") == "bold"


# ------------------------------------------------------------------ checking edugame.json

def _check_picture(value, where, folder, problems):
    if not isinstance(value, str) or value.startswith("/") or ".." in value.split("/") \
            or os.path.splitext(value)[1].lower() not in PICTURES:
        problems.append("%s must be a picture inside the game folder, like art/smiling.svg." % where)
    elif not os.path.isfile(os.path.join(folder, value)):
        problems.append("%s: %s isn't in the game folder." % (where, value))


def _check_colours(colours, where, problems):
    if not isinstance(colours, dict):
        problems.append('%s must hold colours, like {"page": "#1f4e79"}.' % where)
        return
    for key, value in colours.items():
        if key in GRADIENTS:
            stops = value if isinstance(value, list) else [value]
            if not stops or not all(isinstance(s, str) and STOP_RE.match(s) for s in stops) or \
                    (not isinstance(value, list) and " " in str(value)):
                problems.append('%s.%s must be a colour, or a list from top to bottom like ["#fde08f", "#fbbf24 55%%", '
                                '"#f59e2c"].' % (where, key))
        elif key in FLAT:
            if not isinstance(value, str) or not contrast.parse_colour(value):
                problems.append("%s.%s must be a colour, like #1f4e79." % (where, key))
        else:
            problems.append("%s: there's no colour called '%s' (docs/LOOK.md lists them)." % (where, key))


def check(data, folder, problems, making_font=False):
    """Problems with the "look" section. making_font: the title font isn't there yet."""
    if "look" not in data:
        return
    look = data["look"]
    if not isinstance(look, dict) or look.get("style") not in STYLES:
        problems.append('look needs a style: {"style": "bold"} (or "plain", the same as leaving look out).')
        return
    unknown = sorted(set(look) - {"style", "colors", "title_font", "progress", "mascot", "badge"})
    if unknown:
        problems.append("look has no setting called '%s' (style, colors, title_font, progress, mascot, badge)." % unknown[0])
    colours = look.get("colors", {})
    if not isinstance(colours, dict) or set(colours) - {"light", "dark"}:
        problems.append('look.colors must be like {"light": {"page": "#1f4e79"}, "dark": {"page": "#0a1a2a"}}.')
    else:
        for theme, given in colours.items():
            _check_colours(given, "look.colors." + theme, problems)
    font = look.get("title_font")
    if font is not None:
        if not isinstance(font, dict) or not isinstance(font.get("file"), str) or not isinstance(font.get("family"), str) \
                or not FAMILY_RE.match(font["family"]) or not re.match(r"^[\w./-]+\.(woff2?|ttf|otf)$", font["file"]) \
                or font["file"].startswith("/") or ".." in font["file"].split("/"):
            problems.append('look.title_font must be like {"file": "fonts/title.woff2", "family": "My game title"}.')
        elif not making_font and not os.path.isfile(os.path.join(folder, font["file"])):
            problems.append("look.title_font: %s isn't in the game folder (edugame fonts --title makes one)." % font["file"])
    progress = look.get("progress")
    if progress is not None:
        if not isinstance(progress, dict) or set(progress) - {"on", "off", "most"} or "on" not in progress or "off" not in progress:
            problems.append('look.progress must be like {"on": "art/candle-lit.svg", "off": "art/candle-out.svg", "most": 6}.')
        else:
            for key in ("on", "off"):
                _check_picture(progress[key], "look.progress." + key, folder, problems)
            most = progress.get("most", MOST)
            if not isinstance(most, int) or isinstance(most, bool) or not 1 <= most <= 20:
                problems.append("look.progress.most must be a number from 1 to 20.")
    mascot = look.get("mascot")
    if mascot is not None:
        if not isinstance(mascot, dict) or "waiting" not in mascot or set(mascot) - set(MOODS):
            problems.append('look.mascot must name a picture for "waiting", and for any of: %s.' % ", ".join(MOODS[1:]))
        else:
            for mood in MOODS:
                if mood in mascot:
                    _check_picture(mascot[mood], "look.mascot." + mood, folder, problems)
    badge = look.get("badge")
    if badge is not None:
        if not isinstance(badge, dict) or set(badge) != {"small", "big"}:
            problems.append('look.badge must be like {"small": "art/badge.svg", "big": "art/badge-big.svg"}.')
        else:
            for key in ("small", "big"):
                _check_picture(badge[key], "look.badge." + key, folder, problems)


# ------------------------------------------------------------------ colours

def _rgb(colour):
    return contrast.parse_colour(colour)


def mix(a, b, part):
    """Colour a with this part (0 to 1) of b in it."""
    a, b = _rgb(a), _rgb(b)
    return contrast.hexed(tuple(a[i] * (1 - part) + b[i] * part for i in range(3)))


def ratio(a, b):
    return contrast.ratio(_rgb(a), _rgb(b))


def _until(colour, towards, behind, need):
    """The colour, moved towards another a little at a time until it stands out enough from every colour behind it."""
    for step in range(21):
        c = mix(colour, towards, step / 20.0)
        if all(ratio(c, b) >= need for b in behind):
            return c
    return mix(colour, towards, 1)


def stops(value):
    """A gradient's colours, without their places."""
    return [s.split()[0] for s in (value if isinstance(value, list) else [value])]


def _gentle(colour, text):
    """A gradient made from one colour: a little lighter at the top and darker at the bottom, as far as the text on it can
    still be read."""
    for part in (0.22, 0.15, 0.08, 0.0):
        made = [mix(colour, "#ffffff", part), colour + " 55%", mix(colour, "#000000", part * 0.7)]
        if not part or all(ratio(text, s) >= contrast.TEXT for s in stops(made)):
            return made


def _on(colours):
    """Text for these colours: cream or near-black, whichever stands out more."""
    return max((CREAM, DARK_TEXT), key=lambda t: min(ratio(t, c) for c in colours))


def palette(look, color):
    """{"light": {name: value}, "dark": {...}}: every colour of the look, those the game gives and the rest worked out from
    them (from the light theme's page colour, or the game's "color" made dark enough for light text)."""
    given = look.get("colors") or {}
    light_given, dark_given = dict(given.get("light") or {}), dict(given.get("dark") or {})
    hue = light_given.get("page") or _until(color, "#000000", [CREAM], 7)
    dark_hue = hue if ratio(hue, "#ffffff") >= 5 else _until(hue, "#000000", ["#ffffff"], 5)
    out = {}
    for theme, own in (("light", light_given), ("dark", dark_given)):
        c = {}

        def put(name, value):
            c[name] = own.get(name, value() if callable(value) else value)
            if name in GRADIENTS and not isinstance(c[name], list):
                c[name] = [c[name]]

        if theme == "light":
            put("page", hue)
            put("paper", mix(dark_hue, "#ffffff", 0.83))
            put("card", "#fffdf8")
            put("ink", lambda: _until(mix(dark_hue, "#000000", 0.5), "#000000", [c["paper"], c["card"]], 9))
            put("title", lambda: _until(mix(dark_hue, "#000000", 0.25), "#000000", [c["paper"], c["card"]], 7))
            put("edge", lambda: c["ink"])
            put("plain", ["#ffffff", "#fdfbf4 45%", mix(dark_hue, "#ffffff", 0.86)])
            put("done", ["#e6f8ee", "#c9ecd9 55%", "#a5dcc0"])
            put("done_edge", "#007a58")
            put("quiet", lambda: _until(mix(c["ink"], "#8a8a8a", 0.35), "#000000",
                                        [c["paper"], c["card"]] + stops(c["plain"]) + stops(c["done"]), 4.6))
            put("focus", lambda: c["ink"])
            put("right", "#d3f0e2"); put("on_right", "#005c42"); put("wrong", "#fde2d1"); put("on_wrong", "#7d3300")
            put("tint", "rgba(%d,%d,%d,.14)" % _rgb(dark_hue)[:3])
        else:
            put("page", mix(dark_hue, "#0a0c10", 0.72))
            put("paper", mix(dark_hue, "#0a0c10", 0.5))
            put("card", mix(dark_hue, "#0a0c10", 0.3))
            put("plain", lambda: [_until(mix(c["card"], "#ffffff", 0.12), c["card"], ["#f4f0e6"], 6), mix(c["card"], "#ffffff", 0.05) + " 50%",
                                  c["card"]])
            put("ink", "#f4f0e6")
            put("title", "#ffe2a0")
            put("edge", lambda: _until(mix(dark_hue, "#ffffff", 0.55), "#ffffff", [c["paper"], c["card"]] + stops(c["plain"]), 3.2))
            put("done", ["#17694f", "#0f5440 55%", "#0a4131"])
            put("done_edge", "#35c79a")
            put("quiet", lambda: _until("#c9d3dc", "#ffffff", [c["paper"], c["card"]] + stops(c["plain"]) + stops(c["done"]), 4.6))
            put("focus", "#ffffff")
            put("right", "#0d4a38"); put("on_right", "#b9f5df"); put("wrong", "#5c2a0c"); put("on_wrong", "#ffd9c2")
            put("tint", "rgba(%d,%d,%d,.25)" % _rgb(mix(dark_hue, "#ffffff", 0.55))[:3])
        # The page and the header, with the header's buttons on it
        put("on_page", lambda: out["light"]["on_page"] if theme == "dark" and "on_page" in light_given else _on([c["page"]]))
        light_text = ratio(c["on_page"], "#000000") > ratio(c["on_page"], "#ffffff")
        far, near = ("#ffffff", "#000000") if light_text else ("#000000", "#ffffff")
        put("head", lambda: [_until(mix(c["page"], far, 0.16), c["page"], [c["on_page"]], 4.6), mix(c["page"], far, 0.08) + " 55%",
                             mix(c["page"], near, 0.06)])
        put("head_edge", lambda: _until(mix(c["page"], far, 0.55), far, [c["page"]], 3.2))
        put("head_focus", far)
        put("ring", "rgba(%d,%d,%d,.35)" % _rgb(c["on_page"])[:3])
        # The same in both themes, unless the game says otherwise for the dark one: gold for next, and what's pointed at
        base = out.get("light", {})
        put("next", base.get("next") or ["#fde08f", "#fbbf24 55%", "#f59e2c"])
        put("on_next", lambda: base["on_next"] if base and "next" not in own else _on(stops(c["next"])))
        put("hover", base.get("hover") or "#ffeec0")
        put("on_hover", lambda: base["on_hover"] if base and "hover" not in own else _on([c["hover"]]))
        put("tag", base.get("tag") or (lambda: _until(mix(dark_hue, "#000000", 0.25), "#000000", [CREAM], 7)))
        put("on_tag", lambda: base["on_tag"] if base and "tag" not in own else _on([c["tag"]]))
        # The one chosen: the page's colour in the light theme, the title's in the dark one
        if theme == "light":
            put("chosen", lambda: _gentle(_until(dark_hue, "#000000", [CREAM], 5.5), CREAM))
        else:
            put("chosen", ["#ffeec2", "#ffe2a0 55%", "#f5c565"])
        put("on_chosen", lambda: _on(stops(c["chosen"])))
        # one colour for a gradient: made into a gentle one
        for name, text in (("plain", "ink"), ("next", "on_next"), ("done", "ink"), ("chosen", "on_chosen"), ("head", "on_page")):
            if len(c[name]) == 1:
                c[name] = _gentle(stops(c[name])[0], c[text])
        out[theme] = c
    return out


def variables(colours):
    """The --eg-* variables for one theme: {name: CSS value}."""
    out = {}
    for name in FLAT:
        out["--eg-" + name.replace("_", "-")] = colours[name]
    for name in GRADIENTS:
        out["--eg-" + name] = "linear-gradient(%s)" % ",".join(colours[name])
    return out


def rules(data, color):
    """The game's colours and fonts as CSS rules for the two themes."""
    look = section(data)
    colours = palette(look, color)
    light, dark = variables(colours["light"]), variables(colours["dark"])
    family = (look.get("title_font") or {}).get("family")
    light["--eg-title-font"] = ('"%s",' % family if family else "") + TITLE_FONT
    body = "var(--eg-text-font,%s)" % BODY_FONT if textfonts.section(data).get("text") else BODY_FONT
    light["--eg-body-font"] = body
    light["--eg-mark-font"] = ('"%s",' % family if family else "") + '"EduGame Symbols",' + (body if family else TITLE_FONT)
    dark = {k: v for k, v in dark.items() if light.get(k) != v}
    return ":root{%s}" % ";".join("%s:%s" % kv for kv in sorted(light.items())) + \
        ':root[data-theme="dark"]{color-scheme:dark;%s}' % ";".join("%s:%s" % kv for kv in sorted(dark.items()))


def css(data, color, menu=False):
    """The look's stylesheet: the game's colours, then look.css (and look-menu.css with menu)."""
    out = [rules(data, color)]
    for name in ("look.css", "look-menu.css")[:2 if menu else 1]:
        with open(os.path.join(RUNTIME, name), encoding="utf-8") as f:
            out.append(_small(f.read()))
    return "".join(out)


def _small(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text)
    return re.sub(r"\s*([{};,>])\s*", r"\1", text).replace(";}", "}").strip()


# ------------------------------------------------------------------ pictures

def _svg(text):
    """An SVG for a data address: no comments, title, or space between the tags, and only the ids something uses."""
    text = re.sub(r"<\?xml.*?\?>|<!DOCTYPE[^>]*>|<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<(title|desc|metadata)\b[^>]*>.*?</\1>", "", text, flags=re.S)
    used = set(re.findall(r"""(?:url\(['"]?|href=["'])#([^'")]+)""", text))
    text = re.sub(r"""\sid=(["'])(.*?)\1""", lambda m: m.group(0) if m.group(2) in used else "", text)
    return re.sub(r">\s+<", "><", text).strip()


def picture(folder, rel):
    """A picture as the script holds it: an SVG's own text, or a data address for any other kind."""
    path = os.path.join(folder, rel)
    ext = os.path.splitext(rel)[1].lower()
    if ext == ".svg":
        with open(path, encoding="utf-8") as f:
            return _svg(f.read())
    with open(path, "rb") as f:
        return "data:%s;base64,%s" % (MIME[ext], base64.b64encode(f.read()).decode("ascii"))


def pictures(data, folder):
    """{"badge", "progress", "faces", "parts"} for the script. The faces of one mascot share most of their drawing: each tag
    is kept once, in parts, and a face is the list of its parts."""
    look = section(data)
    own = os.path.join(RUNTIME, "pictures")
    badge, progress, mascot = look.get("badge"), look.get("progress"), look.get("mascot") or {}
    out = {"badge": {k: picture(folder, badge[k]) if badge else picture(own, name)
                     for k, name in (("small", "badge.svg"), ("big", "badge-big.svg"))},
           "progress": {k: picture(folder, progress[k]) if progress else picture(own, "star-%s.svg" % k) for k in ("on", "off")},
           "faces": {}, "parts": []}
    out["progress"]["most"] = (progress or {}).get("most", MOST)
    index = {}
    for mood in MOODS:
        if mood not in mascot:
            continue
        text = picture(folder, mascot[mood])
        if not text.startswith("<"):
            out["faces"][mood] = text
            continue
        face = []
        for part in re.findall(r"<[^>]*>|[^<]+", text):
            if part not in index:
                index[part] = len(out["parts"])
                out["parts"].append(part)
            face.append(index[part])
        out["faces"][mood] = face
    return out


def script(project, menu=False):
    """What the build adds to edugame.js for this game: "" on the plainer style."""
    if not is_bold(project.data):
        return ""
    look = section(project.data)
    held = pictures(project.data, project.folder)
    held["css"] = css(project.data, project.color, menu)
    font = look.get("title_font")
    held["font"] = {"file": font["file"], "family": font["family"]} if font else None
    with open(os.path.join(RUNTIME, "look.js"), encoding="utf-8") as f:
        code = f.read()
    return "\n" + code.replace('"__EDUGAME_LOOK__"', json.dumps(held, ensure_ascii=False, sort_keys=True,
                                                                  separators=(",", ":")))


# ------------------------------------------------------------------ the colours' contrast

#: (text, what it can be on), and (edge, what it's against)
TEXTS = (("on_page", ("page", "head")), ("ink", ("paper", "card", "plain", "done")), ("title", ("paper", "card")),
         ("quiet", ("paper", "card", "plain", "done")), ("on_next", ("next",)), ("on_chosen", ("chosen",)),
         ("on_hover", ("hover",)), ("on_tag", ("tag",)), ("on_right", ("right",)), ("on_wrong", ("wrong",)))
EDGES = (("edge", ("paper", "card")), ("done_edge", ("paper", "card")), ("head_edge", ("page",)), ("head_focus", ("page",)),
         ("focus", ("paper", "card")))


def notes(project):
    """[(theme, "look.colors", what, ratio, needed)], as contrast.check_css gives them: the look's colours that may be hard to see. A gradient counts by its worst part."""
    out = []
    if not is_bold(project.data):
        return out
    colours = palette(section(project.data), project.color)
    for theme in ("light", "dark"):
        c = colours[theme]
        for pairs, need, kind in ((TEXTS, contrast.TEXT, "text"), (EDGES, contrast.EDGE, "edge")):
            for front, backs in pairs:
                for back in backs:
                    worst = min(stops(c[back]), key=lambda s: ratio(c[front], s))
                    r = ratio(c[front], worst)
                    if r < need:
                        out.append((theme, "look.colors", "%s (%s) as %s on %s (%s)" % (front, c[front], kind, back, worst), r, need))
    return out
