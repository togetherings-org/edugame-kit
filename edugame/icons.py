"""Game icons: checks against docs/ICONS.md, and the sizes and shapes each platform needs.

An icon is one SVG (edugame.json's "icon"): a coloured rounded square with a flat picture on it. `check`
reads it and returns notes; `make` writes the other shapes (a square for adaptive phone icons, a wide
16:9 card for Kolibri) as SVG, and PNGs of each when `rsvg-convert` is installed (librsvg; optional, like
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

PNG_SIZES = (32, 48, 64, 128, 192, 512)
MASKABLE_SIZES = (192, 512)
WIDE_SIZES = ((480, 270), (960, 540))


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
    """Shapes in drawing order (skipping <title>, <desc>, <defs>, and comments)."""
    skip = {"title", "desc", "defs", "metadata", "style"}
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
        _el, fill, radius = bg
        side = min(w, h)
        if not CORNERS[0] <= radius / side <= CORNERS[1]:
            notes.append("%s: the background square's corners are %.0f%% of its side; use about 22%% (rx=\"14\" on 64)."
                         % (name, 100 * radius / side))
        if fill is None:
            notes.append("%s: the background square has no plain colour (gradients and patterns aren't used)." % name)
        else:
            edges = _edges(root)
            for theme, page in PAGES:
                pc = contrast.parse_colour(page)
                r = contrast.ratio(fill, pc)
                if r >= EDGE_RATIO or any(contrast.ratio(e, pc) >= EDGE_RATIO for e in edges):
                    continue
                notes.append("%s: the background square (%s) is hard to see on %s pages (%.1f:1, needs %.1f:1): "
                             "make it %s, or give it an edge that is (a stroke on the square)."
                             % (name, contrast.hexed(fill), theme, r, EDGE_RATIO,
                                "lighter" if theme == "dark" else "darker"))
    names = {_local(el.tag) for el in root.iter() if isinstance(el.tag, str)}
    if "text" in names:
        notes.append("%s uses <text>, which looks different on each device (fonts differ): draw letters as shapes "
                     "(paths)." % name)
    for bad, why in (("image", "pictures from other files"), ("script", "scripts"),
                     ("foreignObject", "HTML inside the SVG"), ("filter", "filters (blur, shadows)")):
        if bad in names:
            notes.append("%s uses <%s>: icons are flat shapes, without %s." % (name, bad, why))
    for el in root.iter():
        for k, v in el.attrib.items():
            if k.endswith("href") and re.match(r"\s*(https?:)?//", v):
                notes.append("%s links to another server (%s): icons work offline, with everything inside." % (name, v))
                break
    return notes


def check(project):
    """Notes for a game's icon (none when it follows docs/ICONS.md)."""
    if not project.icon:
        return ["edugame.json has no icon, so platforms show a letter on the game's colour: draw one (docs/ICONS.md)."]
    if not project.icon.endswith(".svg"):
        return ["%s isn't an SVG: icons are drawn in SVG, so the kit can make every size from one file (docs/ICONS.md)."
                % project.icon]
    path = os.path.join(project.folder, project.icon)
    if not os.path.isfile(path):
        return []  # Project already reports a missing file.
    with open(path, "rb") as f:
        return check_svg(f.read(), project.icon)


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


def _drop_edges(root):
    """Takes the edge (a stroke round the background square) off: on a square of its own colour it isn't needed."""
    x, y, w, h = view_box(root)
    for el in list(root.iter()):
        if not isinstance(el.tag, str) or _local(el.tag) != "rect":
            continue
        p = _style(el)
        if _colour(p.get("stroke")) and _num(p.get("width"), 0) >= w * 0.9 and _num(p.get("height"), 0) >= h * 0.9:
            for attr in ("stroke", "stroke-width"):
                el.attrib.pop(attr, None)
            if el.get("style"):
                el.set("style", ";".join(part for part in el.get("style").split(";")
                                         if part.split(":")[0].strip() not in ("stroke", "stroke-width")))


def _nest(data, x, y, size, edges=True):
    root = _inner(data)
    if not edges:
        _drop_edges(root)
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


def maskable_svg(data, fallback="#2f6f5e"):
    """For phones that cut icons to their own shape (circles, squircles): the icon at 80% on a square of its
    background colour, so the picture stays inside the part every shape keeps."""
    colour = tile_colour(data, fallback)
    return ('<svg xmlns="%s" viewBox="0 0 100 100" width="512" height="512"><rect width="100" height="100" fill="%s"/>'
            '%s</svg>\n' % (SVG_NS, colour, _nest(data, 10, 10, 80, edges=False)))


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
    import tempfile
    d = tempfile.mkdtemp()
    try:
        src = os.path.join(d, "icon.svg")
        with open(src, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        out = render(src, os.path.join(d, "icon.png"), size, size, tool)
        with open(out, "rb") as f:
            return f.read()
    except (subprocess.CalledProcessError, OSError):
        return None
    finally:
        shutil.rmtree(d, ignore_errors=True)


def make(project, out_dir, pngs=True):
    """Writes the icon's shapes and sizes to out_dir. Returns (paths written, whether PNGs were made)."""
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
    maskable = put("icon-maskable.svg", maskable_svg(data, project.color or "#2f6f5e"))
    wide = put("icon-wide.svg", wide_svg(data, project.color or "#2f6f5e"))
    tool = renderer() if pngs else None
    if tool:
        for s in PNG_SIZES:
            written.append(render(square, os.path.join(out_dir, "icon-%d.png" % s), s, s, tool))
        for s in MASKABLE_SIZES:
            written.append(render(maskable, os.path.join(out_dir, "icon-maskable-%d.png" % s), s, s, tool))
        for w, h in WIDE_SIZES:
            written.append(render(wide, os.path.join(out_dir, "icon-wide-%dx%d.png" % (w, h)), w, h, tool))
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

