"""How well a game's colours stand out, in the light and the dark theme (edugame check's notes).

What counts (WCAG 2.2, as docs/ACCESSIBILITY.md explains):

* **Text** against what's behind it: at least 4.5:1.
* **Things to press** (buttons, inputs, choices) against the page: at least 3:1 for their edge or their fill, so
  they can be found. The same for the kit's header buttons, drawn in the game's `color`.

It reads the game's CSS files: the custom properties set on :root (light) and on [data-theme=dark] (dark), and each
rule that sets `color`, a background or a border. A rule's text is checked against its own background, or the page's
(body's) when it has none. A linear gradient counts by its worst part: every colour in it. A game on the bold look
(look.py) has that look's colours checked too, and its own styles on that look's paper. It can't see colours set from JavaScript or drawn in SVG (a map's countries, a clock's
hands): check those by hand, in both themes. Standard library only.
"""
import os
import re

TEXT = 4.5
EDGE = 3.0

NAMED = {"white": "#ffffff", "black": "#000000", "red": "#ff0000", "green": "#008000", "blue": "#0000ff",
         "gray": "#808080", "grey": "#808080", "silver": "#c0c0c0", "yellow": "#ffff00", "orange": "#ffa500"}

# The kit's own colours (edugame.js), which games use with var().
KIT = {
    "light": {"--eg-good": "#009E73", "--eg-retry": "#F0E442", "--eg-bad": "#D55E00",
              "--eg-good-text": "#007A58", "--eg-bad-text": "#B34E00", "--eg-point": "#fff", "--eg-point-edge": "#000"},
    "dark": {"--eg-good-text": "#3CCF9F", "--eg-bad-text": "#FF8A4C", "--eg-point": "#000", "--eg-point-edge": "#fff"},
}


def _channel(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(rgb):
    r, g, b = rgb[:3]
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_colour(text):
    """(r, g, b, a) from a CSS colour, or None for anything else (gradients, currentColor, inherit, var())."""
    if not text:
        return None
    t = text.strip().lower()
    t = NAMED.get(t, t)
    if t == "transparent":
        return (0, 0, 0, 0.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8):
            return None
        a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)
    m = re.fullmatch(r"rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)", t)
    if m:
        a = m.group(4)
        alpha = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return (float(m.group(1)), float(m.group(2)), float(m.group(3)), alpha)
    return None


def blend(top, under):
    """A see-through colour over a solid one."""
    a = top[3]
    return tuple(top[i] * a + under[i] * (1 - a) for i in range(3)) + (1.0,)


def hexed(c):
    return "#%02x%02x%02x" % tuple(int(round(x)) for x in c[:3])


def _strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def rules(css):
    """(selector, {property: value}) for each rule, @media rules' insides included."""
    css = _strip_comments(css)
    out = []
    for m in re.finditer(r"([^{}@;]+)\{([^{}]*)\}", css):
        sel = m.group(1).strip()
        props = {}
        for decl in m.group(2).split(";"):
            if ":" in decl:
                k, v = decl.split(":", 1)
                props[k.strip().lower()] = v.strip()
        out.append((sel, props))
    return out


def _undark(sel):
    """The selector without its dark-theme part: ':root[data-theme=dark] .card' -> '.card'."""
    sel = sel.replace('"', "").replace("'", "")
    sel = re.sub(r"(:root|html)?\[data-theme=dark\]\s*", "", sel).strip()
    return sel or ":root"


def _is_dark(sel):
    return "data-theme=dark" in sel.replace('"', "").replace("'", "") or "prefers-color-scheme" in sel


class Theme(object):
    def __init__(self, name, variables):
        self.name = name
        self.vars = variables

    def resolve(self, value, depth=0):
        if value is None or depth > 10:
            return None
        value = value.replace("!important", "").strip()
        m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", value)
        if m:
            got = self.vars.get(m.group(1))
            return self.resolve(got if got is not None else m.group(2), depth + 1)
        return parse_colour(value)

    def gradient(self, value, depth=0):
        """The colours of a linear gradient (through var() too), or None: for anything else, or when one can't be read or
        can be seen through (a pattern over another colour)."""
        if value is None or depth > 10:
            return None
        value = value.replace("!important", "").strip()
        m = re.fullmatch(r"var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)", value)
        if m:
            got = self.vars.get(m.group(1))
            return self.gradient(got if got is not None else m.group(2), depth + 1)
        m = re.fullmatch(r"linear-gradient\((.+)\)", value, flags=re.S)
        if not m:
            return None
        parts = [p.strip() for p in re.split(r",(?![^(]*\))", m.group(1))]
        if re.match(r"(to\s|-?[\d.]+(deg|turn|rad)\b)", parts[0]):
            parts = parts[1:]
        colours = [self.resolve(re.sub(r"(\s+-?[\d.]+(%|px|rem|em))+$", "", p)) for p in parts]
        return colours if colours and all(c and c[3] == 1 for c in colours) else None


def themes(all_rules):
    light = dict(KIT["light"])
    for sel, props in all_rules:
        if ":root" in sel and not _is_dark(sel) or sel.strip() in ("html", "body"):
            light.update({k: v for k, v in props.items() if k.startswith("--")})
    dark = dict(light)
    dark.update(KIT["dark"])
    for sel, props in all_rules:
        if _is_dark(sel) and (":root" in sel or sel.strip().startswith("[data-theme") or "html" in sel):
            dark.update({k: v for k, v in props.items() if k.startswith("--")})
    return [Theme("light", light), Theme("dark", dark)]


def _background(props):
    for key in ("background-color", "background"):
        v = props.get(key)
        if v and not re.search(r"gradient|url\(", v):
            return v.split()[0] if key == "background" and not v.startswith(("rgb", "var")) else v
    return None


def _gradient(theme, props):
    """The colours of a rule's gradient background, or None."""
    for key in ("background-image", "background"):
        got = theme.gradient(props.get(key))
        if got:
            return got
    return None


def _border_colour(props):
    for key in ("border-color", "border", "outline"):
        v = props.get(key)
        if not v:
            continue
        if key == "border-color":
            return v.split()[0]
        m = re.search(r"(var\([^)]*\)|#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|\b[a-z]+\b)\s*$", v)
        if m and m.group(1) not in ("none", "solid", "dashed", "dotted"):
            return m.group(1)
    return None


PRESSABLE = re.compile(r"\bbutton\b|\binput\b|\bselect\b|\btextarea\b|\[role=button\]|\.choice|\.level\b|\.eg-menu-item")


PAGE = ("body", "html", ":root", "html, body", "body, html")


def check_css(css, accent=None, default_page=("#ffffff", "#1d232b"), page_colours=None, bold=False):
    """Notes on a stylesheet's colours: [(theme, selector, what, ratio, needed)]. page_colours: (light, dark), what the
    game's text and buttons are on when that isn't the page itself (the bold look's paper). bold: leave out rules that are
    only for the plainer style (html:not([data-look]) ...)."""
    all_rules = [(sel, props) for sel, props in rules(css) if not (bold and ":not([data-look])" in sel)]
    notes = []
    for i, theme in enumerate(themes(all_rules)):
        dark = theme.name == "dark"
        page = None
        for sel, props in all_rules:
            page_rule = sel.strip() in PAGE or (dark and _is_dark(sel) and _undark(sel) in PAGE)
            if page_rule:
                bg = theme.resolve(_background(props)) if _background(props) else None
                if bg and bg[3] > 0:
                    page = bg
        page = parse_colour(page_colours[i]) if page_colours else page or parse_colour(default_page[i])
        page = blend(page, (255, 255, 255, 1.0)) if page[3] < 1 else page
        # The rules as the theme sees them: in the dark theme a "[data-theme=dark] X" rule adds to (and changes) X's.
        seen = []
        merged = {}
        # (dark rules last: "[data-theme=dark] X" is more specific than X, wherever it is in the file)
        for sel, props in sorted(all_rules, key=lambda r: _is_dark(r[0])):
            base_sel = _undark(sel) if _is_dark(sel) else sel
            if _is_dark(sel) and not dark:
                continue
            if base_sel not in merged:
                merged[base_sel] = {}
                seen.append(base_sel)
            merged[base_sel].update(props)
            # "[data-theme=dark] main button" changes the buttons too: count it for "button" as well
            last = base_sel.split()[-1] if _is_dark(sel) and " " in base_sel else None
            if last and last in merged and last != base_sel:
                merged[last].update(props)
        for sel in seen:
            props = dict(merged[sel])
            # a compound selector ("button.level.next", ".item:hover") gets what it doesn't set from its base rule
            m = re.match(r"^(.*?[\w\]-])((?:\.[\w-]+|:[\w-]+)+)$", sel)
            if m and "," not in sel:
                base = merged.get(m.group(1)) or merged.get(re.sub(r"(\.[\w-]+|:[\w-]+)$", "", sel))
                if base:
                    props = dict(base, **props)
            if " " in sel and "," not in sel and sel.split()[-1] in merged and sel.split()[-1] != sel:
                props = dict(merged[sel.split()[-1]], **props)   # "main button" is a button too
            pressed = re.search(r":(hover|focus|focus-visible|active)", sel)
            if pressed and not _background(merged[sel]) and not _gradient(theme, merged[sel]):
                continue          # its background comes from a rule this check can't pair it with
            # (a rule over a base rule's gradient keeps it, unless it sets a plain colour of its own)
            own_first = _background(merged[sel]) and not theme.gradient(merged[sel].get("background"))
            stops = None if own_first else _gradient(theme, props)
            own_bg = theme.resolve(_background(props)) if _background(props) and not stops else None
            behind = blend(own_bg, page) if own_bg and own_bg[3] > 0 else page
            if "color" in props:
                fg = theme.resolve(props["color"])
                if stops and fg:
                    behind = min(stops, key=lambda c: ratio(blend(fg, c), c))      # the part it's hardest to read on
                if fg and fg[3] > 0:
                    fg = blend(fg, behind) if fg[3] < 1 else fg
                    r = ratio(fg, behind)
                    if r < TEXT:
                        notes.append((theme.name, sel, "text %s on %s" % (hexed(fg), hexed(behind)), r, TEXT))
            if PRESSABLE.search(sel) and not re.search(r":(hover|focus|active|disabled)|\[disabled\]", sel):
                edge = theme.resolve(_border_colour(props)) if _border_colour(props) else None
                parts = [ratio(blend(edge, page) if edge[3] < 1 else edge, page)] if edge and edge[3] > 0 else []
                if stops:
                    parts.append(min(ratio(c, page) for c in stops))
                elif own_bg and own_bg[3] > 0:
                    parts.append(ratio(behind, page))
                if parts and max(parts) < EDGE:
                    notes.append((theme.name, sel, "edge or fill against the page %s" % hexed(page), max(parts), EDGE))
        # The accent in this theme: the game's own --eg-accent if its CSS sets one (Bobo na Mi does, in each theme),
        # else edugame.json's colour. The kit writes white on it, or near-black (#111) when white is under 4.5:1
        # (--eg-on-accent), and edges the header's buttons in the text's colour when the accent is under 3:1 against
        # the page, so only an accent that neither white nor near-black can be read on is noted.
        own = theme.resolve("var(--eg-accent)")
        a = own if own and own[3] > 0 else (parse_colour(accent) if accent else None)
        if a:
            a = blend(a, page) if a[3] < 1 else a
            on = max(ratio(a, (255, 255, 255, 1.0)) if ratio(a, (255, 255, 255, 1.0)) >= TEXT else 0,
                     ratio(a, ON_LIGHT_ACCENT))
            if on < TEXT:
                notes.append((theme.name, "the accent (--eg-accent)", "text on %s, white or near-black"
                              % hexed(a), on, TEXT))
    return notes


ON_LIGHT_ACCENT = (17, 17, 17, 1.0)   # #111, the kit's text on a light accent (edugame.js, fitAccent)


def on_accent(colour):
    """The text the kit writes on an accent colour (edugame.js, fitAccent): "#fff", or "#111" when white is under
    4.5:1."""
    a = parse_colour(colour)
    return "#fff" if not a or ratio(a, (255, 255, 255, 1.0)) >= TEXT else "#111"


def check_project(project):
    """Notes for a game: its CSS files (those in the zip), with edugame.json's colour."""
    css = []
    import fnmatch
    patterns = project.menu_files()
    menu_files = []
    if patterns:
        for root, _dirs, names in os.walk(project.folder):
            for name in names:
                rel = os.path.relpath(os.path.join(root, name), project.folder).replace(os.sep, "/")
                if any(fnmatch.fnmatchcase(rel, pat) for pat in patterns):
                    menu_files.append(rel)
    for rel in sorted(set(project.files()) | set(menu_files)):
        if rel.endswith(".css"):
            with open(os.path.join(project.folder, rel), encoding="utf-8", errors="replace") as f:
                css.append(f.read())
    from . import look
    if look.is_bold(project.data):
        # The look's own colours, then the game's styles with them, on the look's paper
        colours = look.palette(look.section(project.data), project.color)
        if project.menu:       # the look's own menu styles win over the starter's
            with open(os.path.join(look.RUNTIME, "look-menu.css"), encoding="utf-8") as f:
                css.append(f.read().replace("html[data-look] ", ""))
        return look.notes(project) + check_css(look.rules(project.data, project.color) + "\n".join(css), accent=project.color,
                                               page_colours=[colours[t]["paper"] for t in ("light", "dark")], bold=True)
    if not css:
        return []
    return check_css("\n".join(css), accent=project.color)
