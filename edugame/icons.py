"""Game icons: checks against docs/ICONS.md, and the sizes and shapes each platform needs.

An icon is one SVG (edugame.json's "icon"): a rounded square with a picture on it, in any style. `check`
reads it and returns notes; `make` writes the other sizes and a wide 16:9 card (Kolibri; the game's and its packages'
own pictures when edugame.json's "icon_wide" names them) as SVG, and PNGs of each when `rsvg-convert` is installed (librsvg; optional, like
libzim for ZIM files). Standard library only.
"""

import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

from . import contrast

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

# The pages icons sit on: the kit's light page and its dark theme's page.
PAGES = (("light", "#ffffff"), ("dark", "#1d232b"))
# A background square (or its edge) needs this much contrast with each page to show its shape.
EDGE_RATIO = 1.5
# Corners: about 22% of the side (14 of 64); between these, any is fine.
CORNERS = (0.12, 0.32)

# What's used: 32 (tab icons), 48 (Kiwix), 64 and 128 (lists like the Faya Spot's home page; 128 for RACHEL),
# 180 (phones' home screens, for a game's website). Larger sizes and "maskable" icons only matter for a site that
# installs as an app (a web manifest), which the kit's sites don't yet.
PNG_SIZES = (32, 48, 64, 128, 180)
WIDE_SIZES = ((480, 270), (960, 540))
_PNG_CACHE = {}


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _num(value, default=0.0):
    if value is None:
        return default
    m = re.match(r"\s*(-?[\d.]+)", str(value))
    return float(m.group(1)) if m else default


def _style(el):
    """An element's presentation attributes, with style="" winning (as in CSS)."""
    props = {k: v for k, v in el.attrib.items()}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            props[k.strip()] = v.strip()
    return props


def _colour(value):
    if not value or value in ("none", "transparent") or value.startswith("url("):
        return None
    try:
        return contrast.parse_colour(value)
    except Exception:
        return None


def parse(data):
    """The SVG's root element, or raises ValueError."""
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="replace")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        raise ValueError("isn't a readable SVG file (%s)" % e)
    if _local(root.tag) != "svg":
        raise ValueError("isn't an SVG file")
    return root


def view_box(root):
    """(x, y, width, height) of the drawing."""
    vb = root.get("viewBox")
    if vb:
        parts = [float(p) for p in re.split(r"[\s,]+", vb.strip()) if p]
        if len(parts) == 4:
            return tuple(parts)
    return (0.0, 0.0, _num(root.get("width"), 64), _num(root.get("height"), 64))


def _drawn(root):
    """Shapes in drawing order (skipping <title>, <desc>, <defs>, comments, and whatever other shapes only refer to)."""
    skip = {"title", "desc", "defs", "metadata", "style", "linearGradient", "radialGradient", "pattern", "filter", "mask",
            "clipPath", "symbol", "marker"}
    out = []

    def walk(el):
        for child in el:
            if not isinstance(child.tag, str):
                continue
            name = _local(child.tag)
            if name in skip:
                continue
            if name in ("g", "a"):
                walk(child)
            else:
                out.append(child)
    walk(root)
    return out


def _fill_colours(root, value):
    """The colours a fill is made of: one, or each of a gradient's. None when it's something else (a pattern)."""
    plain = _colour(value)
    if plain:
        return [plain]
    byid = {el.get("id"): el for el in root.iter() if el.get("id")}
    m = re.match(r"""\s*url\(\s*["']?#([^"')]+)""", value or "")
    el, seen = byid.get(m.group(1)) if m else None, set()
    while el is not None and id(el) not in seen and _local(el.tag) in ("linearGradient", "radialGradient"):
        seen.add(id(el))
        stops = [_colour(_style(s).get("stop-color", "#000000")) for s in el if isinstance(s.tag, str) and _local(s.tag) == "stop"]
        if stops:
            return stops if all(stops) else None
        link = next((v for k, v in el.attrib.items() if k.endswith("href")), "")     # a gradient can take another's colours
        el = byid.get(link.lstrip("#"))
    return None


def background(root):
    """The background square: (element, fill colour, corner radius), or None."""
    x, y, w, h = view_box(root)
    shapes = _drawn(root)
    if not shapes:
        return None
    first = shapes[0]
    if _local(first.tag) != "rect":
        return None
    p = _style(first)

    def size(attr, whole):
        v = p.get(attr)
        if v is None:
            return None
        return whole * _num(v) / 100.0 if str(v).strip().endswith("%") else _num(v)

    rw, rh = size("width", w), size("height", h)
    rx, ry = _num(p.get("x"), x), _num(p.get("y"), y)
    if rw is None or rh is None:
        return None
    if abs(rx - x) > w * 0.02 or abs(ry - y) > h * 0.02 or rw < w * 0.96 or rh < h * 0.96:
        return None
    radius = _num(p.get("rx", p.get("ry")), 0)
    return first, _colour(p.get("fill", "#000000")), radius


def _edges(root):
    """Stroke colours drawn round the icon (a stroke on the background square, or an unfilled square or
    rounded rectangle covering most of the icon)."""
    x, y, w, h = view_box(root)
    out = []
    for el in _drawn(root):
        if _local(el.tag) != "rect":
            continue
        p = _style(el)
        stroke = _colour(p.get("stroke"))
        if not stroke or _num(p.get("stroke-width"), 1) <= 0:
            continue
        if _num(p.get("width"), 0) >= w * 0.9 and _num(p.get("height"), 0) >= h * 0.9:
            out.append(stroke)
    return out


def _not_inside(root, name):
    """Notes on what makes a picture look different, or not work, on another device or offline."""
    notes = []
    names = {_local(el.tag) for el in root.iter() if isinstance(el.tag, str)}
    if "text" in names:
        notes.append("%s uses <text>, which looks different on each device (fonts differ): draw letters as shapes "
                     "(paths)." % name)
    for bad, why in (("image", "pictures from other files"), ("script", "scripts"),
                     ("foreignObject", "HTML inside the SVG")):
        if bad in names:
            notes.append("%s uses <%s>, which doesn't work everywhere: draw it with shapes, without %s." % (name, bad, why))
    for el in root.iter():
        for k, v in el.attrib.items():
            if k.endswith("href") and re.match(r"\s*(https?:)?//", v):
                notes.append("%s links to another server (%s): icons work offline, with everything inside." % (name, v))
                break
    return notes


def check_svg(data, name="icon.svg"):
    """Notes (plain sentences) where the icon doesn't follow docs/ICONS.md."""
    try:
        root = parse(data)
    except ValueError as e:
        return ["%s %s." % (name, e)]
    notes = []
    x, y, w, h = view_box(root)
    if abs(w - h) > 0.01:
        notes.append("%s isn't square (%g by %g): icons are square, like 0 0 64 64." % (name, w, h))
    bg = background(root)
    if not bg:
        notes.append("%s has no background square: draw the picture on a coloured rounded square that fills the icon "
                     "(<rect width=\"64\" height=\"64\" rx=\"14\" .../> first), so it shows on light and dark pages."
                     % name)
    else:
        _el, _fill, radius = bg
        side = min(w, h)
        if not CORNERS[0] <= radius / side <= CORNERS[1]:
            notes.append("%s: the background square's corners are %.0f%% of its side; use about 22%% (rx=\"14\" on 64)."
                         % (name, 100 * radius / side))
        colours = _fill_colours(root, _style(_el).get("fill", "#000000"))
        if colours:                                       # a gradient counts by the part that's hardest to see
            edges = _edges(root)
            for theme, page in PAGES:
                pc = contrast.parse_colour(page)
                fill = min(colours, key=lambda c: contrast.ratio(c, pc))
                r = contrast.ratio(fill, pc)
                if r >= EDGE_RATIO or any(contrast.ratio(e, pc) >= EDGE_RATIO for e in edges):
                    continue
                notes.append("%s: the background square (%s) is hard to see on %s pages (%.1f:1, needs %.1f:1): "
                             "make it %s, or give it an edge that is (a stroke on the square)."
                             % (name, contrast.hexed(fill), theme, r, EDGE_RATIO,
                                "lighter" if theme == "dark" else "darker"))
    return notes + _not_inside(root, name)


def check(project):
    """Notes for a game's icon (none when it follows docs/ICONS.md)."""
    if not project.icon:
        return ["edugame.json has no icon, so platforms show a letter on the game's colour: draw one (docs/ICONS.md)."]
    if not project.icon.endswith(".svg"):
        return ["%s isn't an SVG: icons are drawn in SVG, so the kit can make every size from one file (docs/ICONS.md)."
                % project.icon]
    notes = []
    path = os.path.join(project.folder, project.icon)
    if os.path.isfile(path):      # Project already reports a missing file.
        with open(path, "rb") as f:
            notes = check_svg(f.read(), project.icon)
    for rel in project.wide_pictures().values():
        with open(os.path.join(project.folder, rel), "rb") as f:
            notes += check_wide(f.read(), rel)
    return notes


def check_wide(data, name):
    """Notes where a game's or a package's own wide picture ("icon_wide") isn't one the kit can use."""
    try:
        root = parse(data)
    except ValueError as e:
        return ["%s %s." % (name, e)]
    notes = []
    _x, _y, w, h = view_box(root)
    if not h or abs(w / h - 16 / 9.0) > 0.01:
        notes.append("%s isn't 16:9 (%g by %g): wide pictures are, like 0 0 320 180." % (name, w, h))
    return notes + _not_inside(root, name)


def _mix(c, other, amount):
    return tuple(a + (b - a) * amount for a, b in zip(c, other))


def _inner(data):
    """The icon as an <svg> element string to nest inside another (with its own viewBox)."""
    root = parse(data)
    x, y, w, h = view_box(root)
    root.set("viewBox", "%g %g %g %g" % (x, y, w, h))
    for attr in ("width", "height", "x", "y"):
        root.attrib.pop(attr, None)
    return root


def _nest(data, x, y, size):
    root = _inner(data)
    root.set("x", "%g" % x)
    root.set("y", "%g" % y)
    root.set("width", "%g" % size)
    root.set("height", "%g" % size)
    return ET.tostring(root, encoding="unicode")


def tile_colour(data, fallback="#2f6f5e"):
    bg = background(parse(data))
    if bg and bg[1] is not None:
        return contrast.hexed(bg[1])
    return fallback


def wide_svg(data, fallback="#2f6f5e"):
    """A 16:9 card (Kolibri shows resources and channels as wide cards): the icon on a band a little lighter
    (or, for a light icon, darker) than its background."""
    colour = contrast.parse_colour(tile_colour(data, fallback))
    dark = contrast.luminance(colour) < 0.18
    band = contrast.hexed(_mix(colour, (255, 255, 255) if dark else (0, 0, 0), 0.22 if dark else 0.12))
    return ('<svg xmlns="%s" viewBox="0 0 160 90" width="960" height="540"><rect width="160" height="90" fill="%s"/>'
            '%s</svg>\n' % (SVG_NS, band, _nest(data, 49, 14, 62)))


def renderer():
    """The rsvg-convert program, or None."""
    return shutil.which("rsvg-convert")


def render(svg_path, png_path, width, height, tool=None):
    tool = tool or renderer()
    if not tool:
        raise RuntimeError("PNG files need rsvg-convert (librsvg: apt install librsvg2-bin, brew install librsvg)")
    subprocess.run([tool, "-w", str(width), "-h", str(height), "-o", png_path, svg_path], check=True)
    return png_path


def png_bytes(data, size, fallback="#2f6f5e"):
    """A size x size PNG of the icon, or None when rsvg-convert isn't installed."""
    tool = renderer()
    if not tool:
        return None
    data = data if isinstance(data, bytes) else data.encode("utf-8")
    key = (data, size)
    if key in _PNG_CACHE:
        return _PNG_CACHE[key]
    import tempfile
    d = tempfile.mkdtemp()
    try:
        src = os.path.join(d, "icon.svg")
        with open(src, "wb") as f:
            f.write(data)
        out = render(src, os.path.join(d, "icon.png"), size, size, tool)
        with open(out, "rb") as f:
            _PNG_CACHE[key] = f.read()
        return _PNG_CACHE[key]
    except (subprocess.CalledProcessError, OSError):
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def make(project, out_dir, pngs=True):
    """Writes the icon's shapes and sizes to out_dir, with the game's and each package's own wide picture when they have
    one (icon-wide.svg, icon-wide-<package>.svg). Returns (paths written, whether PNGs were made)."""
    if not project.icon or not project.icon.endswith(".svg"):
        from . import platforms
        data = platforms.plain_icon_svg(project).encode("utf-8")
    else:
        with open(os.path.join(project.folder, project.icon), "rb") as f:
            data = f.read()
    os.makedirs(out_dir, exist_ok=True)
    written = []

    def put(name, text):
        path = os.path.join(out_dir, name)
        with open(path, "wb") as f:
            f.write(text if isinstance(text, bytes) else text.encode("utf-8"))
        written.append(path)
        return path

    square = put("icon.svg", data)
    own = {}
    for package, rel in project.wide_pictures().items():
        with open(os.path.join(project.folder, rel), "rb") as f:
            own[package] = f.read()
    wides = [put("icon-wide.svg", own.pop(None, None) or wide_svg(data, project.color or "#2f6f5e"))]
    wides += [put("icon-wide-%s.svg" % package, picture) for package, picture in own.items()]
    tool = renderer() if pngs else None
    if tool:
        for s in PNG_SIZES:
            written.append(render(square, os.path.join(out_dir, "icon-%d.png" % s), s, s, tool))
        for wide in wides:
            for w, h in WIDE_SIZES:
                written.append(render(wide, "%s-%dx%d.png" % (wide[:-len(".svg")], w, h), w, h, tool))
    return written, bool(tool)


def write_zip(project, written, zip_dir):
    """A zip of the icon files, named like the game's zips (<game>-<version>-icons.zip), for a release."""
    import zipfile
    from .build import file_name
    os.makedirs(zip_dir, exist_ok=True)
    path = os.path.join(zip_dir, file_name(project, suffix="-icons"))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(written):
            z.write(f, os.path.basename(f))
    return path

