#!/usr/bin/env python3
"""Build every PVE Center brand asset from one geometry.

The mark, the wordmark (IBM Plex Sans 600, outlined) and the banners are described
once as simple scenes (rounded rectangles, circles, glyph outlines) and written both
as SVG and as PNG, so the vector and raster files can never drift apart.

Requirements: Python 3.9+, Pillow, fonttools, uharfbuzz, and the IBM Plex fonts from
the website repository (`npm install` in ../../pve-center-website).

    python3 build_brand.py            # brand kit only (this repository)
    python3 build_brand.py --apps     # also write the icons of the sibling app repositories
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent  # folder holding the five repositories side by side

# --- Palette ---------------------------------------------------------------

INK = "#0B0E14"
INK_2 = "#131823"
PAPER = "#F6F7F9"
ACCENT = "#3B76FF"
ACCENT_DEEP = "#2459E0"
WHITE = "#FFFFFF"
DOT = "#46E08A"
LINE_LIGHT = "#E3E6EB"
LOCKUP_GAP = 0.3  # em between the mark box and the wordmark


def rgba(color: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    color = color.lstrip("#")
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16), round(alpha * 255))


# --- Fonts -----------------------------------------------------------------

FONT_DIR = ROOT / "pve-center-website" / "node_modules" / "@fontsource"
FONT_FILES = {
    "sans-400": "ibm-plex-sans/files/ibm-plex-sans-latin-400-normal.woff",
    "sans-600": "ibm-plex-sans/files/ibm-plex-sans-latin-600-normal.woff",
    "mono-400": "ibm-plex-mono/files/ibm-plex-mono-latin-400-normal.woff",
}


class Font:
    def __init__(self, path: Path) -> None:
        self.tt = TTFont(str(path))
        self.tt.flavor = None
        buffer = io.BytesIO()
        self.tt.save(buffer)
        self.hb = hb.Font(hb.Face(buffer.getvalue()))
        self.upm = self.tt["head"].unitsPerEm
        self.cap_height = getattr(self.tt["OS/2"], "sCapHeight", 0) or 700
        self.glyphs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()

    def shape(self, text: str, tracking_em: float) -> tuple[list[tuple[str, float]], float]:
        """Glyph names with their x origin (font units), and the total advance."""
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True, "liga": False})
        placed: list[tuple[str, float]] = []
        cursor = 0.0
        tracking = tracking_em * self.upm
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            placed.append((self.order[info.codepoint], cursor + pos.x_offset))
            cursor += pos.x_advance + tracking
        return placed, cursor - tracking


_fonts: dict[str, Font] = {}


def font(key: str) -> Font:
    if key not in _fonts:
        path = FONT_DIR / FONT_FILES[key]
        if not path.exists():
            sys.exit(f"Missing font {path}. Run `npm install` in pve-center-website first.")
        _fonts[key] = Font(path)
    return _fonts[key]


class FlattenPen(BasePen):
    """Turns glyph outlines into polylines for the rasterizer."""

    def __init__(self, glyph_set, steps: int = 12) -> None:
        super().__init__(glyph_set)
        self.steps = steps
        self.contours: list[list[tuple[float, float]]] = []

    def _moveTo(self, pt):
        self.contours.append([pt])

    def _lineTo(self, pt):
        self.contours[-1].append(pt)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.contours[-1][-1]
        for i in range(1, self.steps + 1):
            t = i / self.steps
            mt = 1 - t
            self.contours[-1].append(
                (
                    mt**3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t**3 * p3[0],
                    mt**3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t**3 * p3[1],
                )
            )


# --- Scene -----------------------------------------------------------------


class Scene:
    """A flat drawing that can be written as SVG or rasterized with Pillow."""

    def __init__(self, width: float, height: float, title: str = "PVE Center") -> None:
        self.w = width
        self.h = height
        self.title = title
        self.items: list[tuple] = []

    # Primitives ------------------------------------------------------------

    def rect(self, x, y, w, h, r=0.0, fill=WHITE, alpha=1.0, stroke=None, stroke_width=1.0):
        self.items.append(("rect", x, y, w, h, r, fill, alpha, stroke, stroke_width))
        return self

    def circle(self, cx, cy, r, fill=WHITE, alpha=1.0):
        self.items.append(("circle", cx, cy, r, fill, alpha))
        return self

    def text_width(self, text: str, size: float, key: str, tracking: float = 0.0) -> float:
        f = font(key)
        return f.shape(text, tracking)[1] * size / f.upm

    def text(self, text, x, baseline, size, key, fill=WHITE, alpha=1.0, tracking=0.0, anchor="start"):
        f = font(key)
        placed, advance = f.shape(text, tracking)
        scale = size / f.upm
        width = advance * scale
        if anchor == "middle":
            x -= width / 2
        elif anchor == "end":
            x -= width
        self.items.append(("text", text, x, baseline, scale, key, placed, fill, alpha))
        return width

    def mark(self, x, y, side, blades=WHITE, dot=DOT):
        """The three blades in a `side` × `side` box (64-unit grid)."""
        u = side / 64
        self.rect(x + 10 * u, y + 12 * u, 44 * u, 11 * u, 5.5 * u, blades)
        self.rect(x + 10 * u, y + 26.5 * u, 44 * u, 11 * u, 5.5 * u, blades)
        self.rect(x + 10 * u, y + 41 * u, 27 * u, 11 * u, 5.5 * u, blades)
        self.circle(x + 48.5 * u, y + 46.5 * u, 5.5 * u, dot)
        return self

    def lockup(self, x, cy, size, blades, ink, dot=DOT, anchor="start"):
        """Mark + « PVE Center » on one line. `x` is the left edge of the visible mark."""
        box = 1.5 * size
        u = box / 64
        text_w = self.text_width("PVE Center", size, "sans-600", -0.02)
        total = 44 * u + 10 * u + LOCKUP_GAP * size + text_w
        if anchor == "middle":
            x -= total / 2
        self.mark(x - 10 * u, cy - box / 2, box, blades, dot)
        baseline = cy + font("sans-600").cap_height / font("sans-600").upm * size / 2
        self.text("PVE Center", x + 54 * u + LOCKUP_GAP * size, baseline, size, "sans-600", ink, tracking=-0.02)
        return total

    # SVG -------------------------------------------------------------------

    def svg(self) -> str:
        def n(value: float) -> str:
            return f"{value:.3f}".rstrip("0").rstrip(".")

        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(self.w)} {n(self.h)}" '
            f'width="{n(self.w)}" height="{n(self.h)}" role="img" aria-label="{self.title}">',
            f"  <title>{self.title}</title>",
        ]
        for item in self.items:
            kind = item[0]
            if kind == "rect":
                _, x, y, w, h, r, fill, alpha, stroke, sw = item
                attrs = f'x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"'
                if r:
                    attrs += f' rx="{n(r)}"'
                attrs += f' fill="{fill}"'
                if alpha < 1:
                    attrs += f' fill-opacity="{n(alpha)}"'
                if stroke:
                    attrs += f' stroke="{stroke}" stroke-width="{n(sw)}"'
                out.append(f"  <rect {attrs}/>")
            elif kind == "circle":
                _, cx, cy, r, fill, alpha = item
                opacity = f' fill-opacity="{n(alpha)}"' if alpha < 1 else ""
                out.append(f'  <circle cx="{n(cx)}" cy="{n(cy)}" r="{n(r)}" fill="{fill}"{opacity}/>')
            else:
                _, text, x, baseline, scale, key, placed, fill, alpha = item
                f = font(key)
                pen = SVGPathPen(f.glyphs, ntos=lambda v: n(v))
                for name, gx in placed:
                    f.glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x + gx * scale, baseline)))
                opacity = f' fill-opacity="{n(alpha)}"' if alpha < 1 else ""
                out.append(f'  <path aria-label="{text}" fill="{fill}"{opacity} d="{pen.getCommands()}"/>')
        out.append("</svg>")
        return "\n".join(out) + "\n"

    # Raster ----------------------------------------------------------------

    def png(self, scale: float = 1.0, background: str | None = None) -> Image.Image:
        out_w, out_h = round(self.w * scale), round(self.h * scale)
        ss = 4 if max(out_w, out_h) <= 2400 else 2
        k = scale * ss
        size = (out_w * ss, out_h * ss)
        canvas = Image.new("RGBA", size, rgba(background) if background else (0, 0, 0, 0))

        def paint(mask: Image.Image, origin: tuple[int, int], fill: str, alpha: float) -> None:
            if alpha < 1:
                mask = mask.point(lambda v: round(v * alpha))
            layer = Image.new("RGBA", mask.size, rgba(fill))
            layer.putalpha(mask)
            canvas.alpha_composite(layer, origin)

        for item in self.items:
            kind = item[0]
            if kind == "rect":
                _, x, y, w, h, r, fill, alpha, stroke, sw = item
                x0, y0 = round(x * k), round(y * k)
                mw, mh = max(1, round(w * k)), max(1, round(h * k))
                mask = Image.new("L", (mw, mh), 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, mw - 1, mh - 1), radius=r * k, fill=255)
                if stroke:
                    paint(mask, (x0, y0), stroke, 1.0)
                    inset = max(1, round(sw * k))
                    inner = Image.new("L", (mw, mh), 0)
                    ImageDraw.Draw(inner).rounded_rectangle(
                        (inset, inset, mw - 1 - inset, mh - 1 - inset), radius=max(0, r * k - inset), fill=255
                    )
                    paint(inner, (x0, y0), fill, alpha)
                else:
                    paint(mask, (x0, y0), fill, alpha)
            elif kind == "circle":
                _, cx, cy, r, fill, alpha = item
                d = max(1, round(2 * r * k))
                mask = Image.new("L", (d, d), 0)
                ImageDraw.Draw(mask).ellipse((0, 0, d - 1, d - 1), fill=255)
                paint(mask, (round((cx - r) * k), round((cy - r) * k)), fill, alpha)
            else:
                _, _text, x, baseline, gscale, key, placed, fill, alpha = item
                f = font(key)
                for name, gx in placed:
                    pen = FlattenPen(f.glyphs)
                    f.glyphs[name].draw(pen)
                    contours = [c for c in pen.contours if len(c) > 2]
                    if not contours:
                        continue
                    pts = [
                        [((x + (gx + px) * gscale) * k, (baseline - py * gscale) * k) for px, py in c]
                        for c in contours
                    ]
                    xs = [p[0] for c in pts for p in c]
                    ys = [p[1] for c in pts for p in c]
                    ox, oy = int(min(xs)) - 1, int(min(ys)) - 1
                    mw, mh = int(max(xs)) - ox + 2, int(max(ys)) - oy + 2
                    mask = Image.new("1", (mw, mh), 0)
                    for c in pts:  # even-odd fill keeps the counters of P, e, …
                        one = Image.new("1", (mw, mh), 0)
                        ImageDraw.Draw(one).polygon([(px - ox, py - oy) for px, py in c], fill=1)
                        mask = ImageChops.logical_xor(mask, one)
                    paint(mask.convert("L"), (ox, oy), fill, alpha)
        return canvas.resize((out_w, out_h), Image.LANCZOS) if ss != 1 else canvas


# --- Scenes ----------------------------------------------------------------


def mark_scene(blades: str, dot: str) -> Scene:
    return Scene(64, 64, "PVE Center mark").mark(0, 0, 64, blades, dot)


def icon_scene(size: float = 512, rounded: bool = True, mark_ratio: float = 0.66) -> Scene:
    scene = Scene(size, size, "PVE Center icon")
    scene.rect(0, 0, size, size, size * 0.23 if rounded else 0, ACCENT)
    side = size * mark_ratio
    scene.mark((size - side) / 2, (size - side) / 2, side, WHITE, DOT)
    return scene


def logo_scene(dark: bool, size: float = 64) -> Scene:
    pad = 0.5 * size
    probe = Scene(1, 1)
    width = probe.lockup(0, 0, size, WHITE, WHITE)
    scene = Scene(round(width + 2 * pad), round(1.5 * size * 40 / 64 + 2 * pad), "PVE Center")
    scene.lockup(pad, scene.h / 2, size, ACCENT if dark else ACCENT_DEEP, WHITE if dark else INK)
    return scene


def stacked_scene(dark: bool, size: float = 48) -> Scene:
    box = 4 * size
    text_w = Scene(1, 1).text_width("PVE Center", size, "sans-600", -0.02)
    pad = 0.75 * size
    width = round(max(text_w, box * 44 / 64) + 2 * pad)
    height = round(box * 40 / 64 + 0.75 * size + size + 2 * pad)
    scene = Scene(width, height, "PVE Center")
    scene.mark((width - box) / 2, pad - box * 12 / 64, box, ACCENT if dark else ACCENT_DEEP, DOT)
    baseline = pad + box * 40 / 64 + 0.75 * size + 0.72 * size
    scene.text("PVE Center", width / 2, baseline, size, "sans-600", WHITE if dark else INK, tracking=-0.02, anchor="middle")
    return scene


BANNER_LINES = {
    "en": ("Proxmox VE & homelab monitoring", "Web · iOS · macOS · tvOS · Windows · Linux · Android"),
    "fr": ("Supervision Proxmox VE et homelab", "Web · iOS · macOS · tvOS · Windows · Linux · Android"),
}


def banner_scene(dark: bool, lang: str = "en", width=1280, height=360, radius=28, size=68, lines=None) -> Scene:
    scene = Scene(width, height, "PVE Center — " + BANNER_LINES[lang][0])
    if dark:
        scene.rect(0, 0, width, height, radius, INK)
    else:
        scene.rect(0, 0, width, height, radius, PAPER, stroke=LINE_LIGHT, stroke_width=1.5)
    ink = WHITE if dark else INK
    accent = ACCENT if dark else ACCENT_DEEP
    lines = BANNER_LINES[lang] if lines is None else lines
    mono = size * 0.36
    gap = size * 0.46
    rule_h = max(3, size * 0.1)
    block = 1.5 * size * 40 / 64 + gap + rule_h + (gap + (len(lines) - 1) * mono * 1.55 + mono * 0.72 if lines else 0)
    top = (height - block) / 2
    cy = top + 1.5 * size * 20 / 64
    scene.lockup(width / 2, cy, size, accent, ink, anchor="middle")
    y = top + 1.5 * size * 40 / 64 + gap
    scene.rect(width / 2 - size * 0.85, y, size * 1.7, rule_h, rule_h / 2, accent)
    y += rule_h + gap + mono * 0.72
    for line in lines:
        scene.text(line, width / 2, y, mono, "mono-400", ink, alpha=0.62, anchor="middle")
        y += mono * 1.55
    return scene


# --- Writers ---------------------------------------------------------------


def save_svg(scene: Scene, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(scene.svg(), encoding="utf-8")


def save_png(image: Image.Image, path: Path, opaque: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if opaque:
        image = image.convert("RGB")
    image.save(path, optimize=True)


def icon_png(size: int, rounded: bool = True, mark_ratio: float = 0.66) -> Image.Image:
    return icon_scene(512, rounded, mark_ratio).png(size / 512)


def mac_icon(size: int) -> Image.Image:
    """macOS style: the tile sits inside the canvas with a soft shadow."""
    big = 1024
    tile = icon_scene(824, True, 0.66 if size > 32 else 0.78).png(1.0)
    shadow = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    shadow_mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(shadow_mask).rounded_rectangle((100, 112, 924, 936), radius=824 * 0.23, fill=110)
    shadow.putalpha(shadow_mask.filter(ImageFilter.GaussianBlur(18)))
    shadow.alpha_composite(tile, (100, 100))
    return shadow if size == big else shadow.resize((size, size), Image.LANCZOS)


def build_kit() -> None:
    svg = HERE / "SVG"
    png = HERE / "PNG"
    save_svg(mark_scene(ACCENT, DOT), svg / "mark.svg")
    save_svg(mark_scene(ACCENT_DEEP, DOT), svg / "mark-on-light.svg")
    save_svg(mark_scene(WHITE, WHITE), svg / "mark-mono-white.svg")
    save_svg(mark_scene(INK, INK), svg / "mark-mono-ink.svg")
    save_svg(icon_scene(512, True), svg / "icon-logo.svg")
    save_svg(icon_scene(512, False), svg / "avatar.svg")
    for dark in (True, False):
        tone = "dark" if dark else "light"
        save_svg(logo_scene(dark), svg / f"logo-{tone}.svg")
        save_svg(stacked_scene(dark), svg / f"logo-stacked-{tone}.svg")
        save_png(logo_scene(dark).png(2), png / f"logo-{tone}@2x.png")
        save_png(stacked_scene(dark).png(2), png / f"logo-stacked-{tone}@2x.png")
        name = "solid" if dark else "light"
        save_svg(banner_scene(dark, "en"), svg / f"banner-logo-{name}.svg")
        save_svg(banner_scene(dark, "fr"), svg / f"banner-logo-{name}-fr.svg")
    save_png(mark_scene(ACCENT, DOT).png(8), png / "mark-512.png")
    save_png(mark_scene(ACCENT_DEEP, DOT).png(8), png / "mark-on-light-512.png")
    for size in (1024, 512, 256):
        save_png(icon_png(size, True), png / f"icon-{size}.png")
    save_png(icon_png(512, False), png / "avatar-512.png", opaque=True)
    save_png(icon_png(512, True), HERE / "icon-logo-512.png")
    # Repository social preview (GitHub: Settings → Social preview) and Open Graph image.
    social = banner_scene(True, "en", 1280, 640, 0, 92)
    save_png(social.png(1, INK), png / "social-preview.png", opaque=True)
    print("brand kit written to", HERE)


def web_icons(public: Path) -> None:
    """Favicons shared by the web panel, the desktop/Android client and the website."""
    save_svg(icon_scene(512, True), public / "icon.svg")
    save_png(icon_png(192, True), public / "icon-192.png")
    save_png(icon_png(512, True), public / "icon-512.png")
    save_png(icon_png(512, False, 0.56), public / "icon-maskable-512.png", opaque=True)
    save_png(icon_png(180, False), public / "apple-touch-icon.png", opaque=True)


def build_apple(repo: Path) -> None:
    assets = repo / "PVECenter" / "Resources" / "Assets.xcassets"
    app = assets / "AppIcon.appiconset"
    save_png(icon_png(1024, False), app / "AppIcon-1024.png", opaque=True)
    for size in (16, 32, 64, 128, 256, 512, 1024):
        save_png(mac_icon(size), app / f"AppIcon-mac-{size}.png")

    tv = assets / "tvOS App Icon & Top Shelf Image.brandassets"

    def tv_back(w: int, h: int) -> Image.Image:
        return Scene(w, h).rect(0, 0, w, h, 0, ACCENT).png(1, ACCENT)

    def tv_front(w: int, h: int) -> Image.Image:
        side = h * 0.74
        return Scene(w, h).mark((w - side) / 2, (h - side) / 2, side, WHITE, DOT).png(1)

    small = tv / "App Icon.imagestack"
    for suffix, (w, h) in {"": (400, 240), "@2x": (800, 480)}.items():
        save_png(tv_back(w, h), small / "Back.imagestacklayer" / "Content.imageset" / f"Back{suffix}.png", opaque=True)
        save_png(tv_front(w, h), small / "Front.imagestacklayer" / "Content.imageset" / f"Front{suffix}.png")
    store = tv / "App Icon - App Store.imagestack"
    save_png(tv_back(1280, 768), store / "Back.imagestacklayer" / "Content.imageset" / "Back.png", opaque=True)
    save_png(tv_front(1280, 768), store / "Front.imagestacklayer" / "Content.imageset" / "Front.png")

    for name, base_w in (("Top Shelf Image", 1920), ("Top Shelf Image Wide", 2320)):
        stem = "TopShelf" if base_w == 1920 else "TopShelfWide"
        scene = banner_scene(True, "en", base_w, 720, 0, 168, lines=("Proxmox VE · Homelab",))
        for suffix, scale in (("", 1), ("@2x", 2)):
            save_png(scene.png(scale, INK), tv / f"{name}.imageset" / f"{stem}{suffix}.png", opaque=True)
    print("Apple icons written to", assets)


def build_clients(repo: Path) -> None:
    web_icons(repo / "public")
    icons = repo / "src-tauri" / "icons"
    for name, size in {
        "32x32.png": 32, "64x64.png": 64, "128x128.png": 128, "128x128@2x.png": 256, "icon.png": 512,
        "Square30x30Logo.png": 30, "Square44x44Logo.png": 44, "Square71x71Logo.png": 71,
        "Square89x89Logo.png": 89, "Square107x107Logo.png": 107, "Square142x142Logo.png": 142,
        "Square150x150Logo.png": 150, "Square284x284Logo.png": 284, "Square310x310Logo.png": 310,
        "StoreLogo.png": 50,
    }.items():
        save_png(icon_png(size, True), icons / name)
    icon_png(256, True).save(icons / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    mac_icon(1024).save(icons / "icon.icns")

    res = repo / "android" / "app" / "src" / "main" / "res"
    for density, factor in {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2, "xxhdpi": 3, "xxxhdpi": 4}.items():
        folder = res / f"mipmap-{density}"
        fg = round(108 * factor)
        side = fg * 0.6  # keeps the mark inside the 66 dp adaptive-icon safe zone
        save_png(Scene(fg, fg).mark((fg - side) / 2, (fg - side) / 2, side, WHITE, DOT).png(1), folder / "ic_launcher_foreground.png")
        legacy = round(48 * factor)
        save_png(icon_png(legacy, True), folder / "ic_launcher.png")
        round_icon = Scene(512, 512)
        round_icon.circle(256, 256, 256, ACCENT)
        round_icon.mark(256 - 512 * 0.3, 256 - 512 * 0.3, 512 * 0.6, WHITE, DOT)
        save_png(round_icon.png(legacy / 512), folder / "ic_launcher_round.png")
    (res / "values" / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        f'    <color name="ic_launcher_background">{ACCENT}</color>\n</resources>\n',
        encoding="utf-8",
    )
    for splash in sorted(res.glob("drawable*/splash.png")):
        w, h = Image.open(splash).size
        side = min(w, h) * 0.34
        scene = Scene(w, h).mark((w - side) / 2, (h - side) / 2, side, ACCENT, DOT)
        save_png(scene.png(1, INK), splash, opaque=True)
    print("client icons written to", repo)


def build_apps() -> None:
    build_apple(ROOT / "pve-center-apple")
    build_clients(ROOT / "pve-center-clients")
    web_icons(ROOT / "pve-panel" / "frontend" / "public")
    site = ROOT / "pve-center-website" / "docs" / "public"
    web_icons(site)
    save_svg(mark_scene(ACCENT, DOT), site / "mark-dark.svg")
    save_svg(mark_scene(ACCENT_DEEP, DOT), site / "mark-light.svg")
    save_png(banner_scene(True, "en", 1200, 630, 0, 88).png(1, INK), site / "og-image.png", opaque=True)
    print("web icons written")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apps", action="store_true", help="also write the icons of the sibling repositories")
    args = parser.parse_args()
    build_kit()
    if args.apps:
        build_apps()
