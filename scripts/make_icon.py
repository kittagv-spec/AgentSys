#!/usr/bin/env python3
"""Generate the AgentSys icon set deterministically (Pillow only, no design tools).

Master render is drawn at 4x supersampling, downscaled to 1024, then exported:
  assets/icon.svg                     - vector master (hand-written twin of this mark)
  assets/icons/agentsys-{size}.png    - 16..1024 PNG exports
  assets/icon.ico                     - multi-resolution Windows icon (exes + installer)
  app/frontend/public/*               - favicon set for the Vite frontend

Design: dark slate -> indigo gradient rounded square; an "A" formed by three
connected agent nodes (apex node in cyan = the active agent core); subtle glow.
Silhouette stays legible at 16 px.

Usage:  py -3.12 scripts/make_icon.py
"""
from __future__ import annotations

import pathlib
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
ICONS = ASSETS / "icons"
PUBLIC = ROOT / "app" / "frontend" / "public"

MASTER = 1024
SS = 4  # supersample factor

BG_TOP = (17, 24, 39)       # slate-900
BG_BOTTOM = (67, 56, 202)   # indigo-700
GLOW = (103, 232, 249)      # cyan-300
NODE = (255, 255, 255)
APEX = (125, 243, 255)      # near-cyan highlight for the core node

RADIUS_FRAC = 0.22          # corner radius as fraction of canvas


def _rounded_bg(size: int) -> Image.Image:
    """Diagonal slate->indigo gradient inside a rounded square."""
    big = size * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    # Diagonal gradient (slate top-left -> indigo bottom-right). Built small
    # and upscaled; a per-pixel loop at 4x would waste seconds.
    small = 512
    grad_small = Image.new("RGBA", (small, small))
    gpx = grad_small.load()
    for y in range(small):
        for x in range(small):
            f = (x + y) / (2 * small - 2)
            gpx[x, y] = (
                int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * f),
                int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * f),
                int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * f),
                255,
            )
    grad = grad_small.resize((big, big), Image.BILINEAR)
    mask = Image.new("L", (big, big), 0)
    md = ImageDraw.Draw(mask)
    r = int(big * RADIUS_FRAC)
    md.rounded_rectangle([0, 0, big - 1, big - 1], radius=r, fill=255)
    img.paste(grad, (0, 0), mask)

    # Subtle top-edge highlight to give the tile physical depth.
    hl = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hd.rounded_rectangle([int(big*0.02), int(big*0.02), big - int(big*0.02),
                          big - int(big*0.02)], radius=int(r*0.96),
                         outline=(255, 255, 255, 26), width=max(2, big//512))
    img = Image.alpha_composite(img, hl)
    return img


def _mark_paths(size: int) -> dict[str, list[tuple[float, float]]]:
    """Key geometry of the node-'A' mark, in unit coords scaled to `size`."""
    s = size / MASTER
    return {
        "apex": (512 * s, 296 * s),
        "bl": (322 * s, 742 * s),
        "br": (702 * s, 742 * s),
        "cbar_l": (397 * s, 566 * s),
        "cbar_r": (627 * s, 566 * s),
        "spark1": (612 * s, 226 * s),
        "spark2": (432 * s, 194 * s),
    }


def _draw_mark(draw: ImageDraw.ImageDraw, size: int, *, flat: bool = False) -> None:
    """Draw the mark onto `draw`. If `flat`, use solid cyan for glow layer."""
    p = _mark_paths(size)
    s = size / MASTER
    leg_w = int(66 * s)
    bar_w = int(50 * s)
    node_r = int(58 * s)
    apex_r = int(64 * s)
    line_col = GLOW if flat else NODE
    apex_col = GLOW if flat else APEX

    # Legs and crossbar (round caps via joint="curve" lines).
    draw.line([p["apex"], p["bl"]], fill=line_col, width=leg_w)
    draw.line([p["apex"], p["br"]], fill=line_col, width=leg_w)
    draw.line([p["cbar_l"], p["cbar_r"]], fill=line_col, width=bar_w)
    # Round the stroke ends.
    for pt in (p["bl"], p["br"]):
        draw.ellipse([pt[0]-leg_w/2, pt[1]-leg_w/2, pt[0]+leg_w/2, pt[1]+leg_w/2],
                     fill=line_col)
    # Node discs cap the three vertices.
    for pt in (p["bl"], p["br"]):
        draw.ellipse([pt[0]-node_r, pt[1]-node_r, pt[0]+node_r, pt[1]+node_r],
                     fill=line_col)
    draw.ellipse([p["apex"][0]-apex_r, p["apex"][1]-apex_r,
                  p["apex"][0]+apex_r, p["apex"][1]+apex_r], fill=apex_col)
    if not flat:
        # Spark accents: the "agent is thinking" cue.
        for pt, r in ((p["spark1"], 17), (p["spark2"], 12)):
            draw.ellipse([pt[0]-r, pt[1]-r, pt[0]+r, pt[1]+r], fill=GLOW)


def render(master: int = MASTER) -> Image.Image:
    img = _rounded_bg(master)
    big = master * SS

    # Soft cyan glow behind the mark.
    glow = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    _draw_mark(gd, big, flat=True)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=26 * SS))
    a = glow.split()[3].point(lambda v: int(v * 0.55))
    glow.putalpha(a)
    img = Image.alpha_composite(img, glow.resize(img.size, Image.LANCZOS))

    # Crisp mark on its own layer (supersampled), then downscale-composite.
    mark = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    md = ImageDraw.Draw(mark)
    _draw_mark(md, big)
    mark = mark.resize(img.size, Image.LANCZOS)
    img = Image.alpha_composite(img, mark)

    return img.resize((master, master), Image.LANCZOS)


def main() -> None:
    ICONS.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    img = render()

    sizes = [16, 24, 32, 48, 64, 128, 180, 192, 256, 512, 1024]
    for size in sizes:
        out = img.resize((size, size), Image.LANCZOS) if size != MASTER else img
        out.save(ICONS / f"agentsys-{size}.png")

    # Windows multi-resolution icon (used by PyInstaller exes + NSIS installer).
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64),
                 (128, 128), (256, 256)]
    img.resize((256, 256), Image.LANCZOS).save(
        ASSETS / "icon.ico", sizes=ico_sizes)

    # Frontend favicon set (Vite public/ is served at the web root).
    img.resize((32, 32), Image.LANCZOS).save(PUBLIC / "favicon.png")
    img.resize((180, 180), Image.LANCZOS).save(PUBLIC / "apple-touch-icon.png")
    img.resize((192, 192), Image.LANCZOS).save(PUBLIC / "icon-192.png")
    img.resize((512, 512), Image.LANCZOS).save(PUBLIC / "icon-512.png")

    print(f"Icon set written: {ICONS} ({len(sizes)} PNGs), "
          f"{ASSETS / 'icon.ico'}, {PUBLIC} (4 files)")


if __name__ == "__main__":
    main()
