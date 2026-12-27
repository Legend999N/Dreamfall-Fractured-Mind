"""Upgrade DreamFall Episode 1 Reality Bedroom sprites to cohesive 2x GBA pixel art.

Uses only Pygame (zero extra dependencies). Every asset is authored on a strict
half-resolution logical pixel grid and nearest-neighbor scaled 2x so the room,
props, tiles, and protagonist share identical pixel cluster density.

Originals should be backed up before running if you want side-by-side comparison.
Preserves every canvas dimension, filename, and character identity anchor.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "bedroom"
SPRITES = ART / "sprites"
CANDIDATES = ART / "candidates"

# ---------------------------------------------------------------------------
# Master hue-shifted warm-morning GBA palette (cool plum shadows, warm cream highlights)
# ---------------------------------------------------------------------------
C = {
    # Ink & selective outlines
    "ink": (43, 29, 32, 255),
    "sel_wood": (78, 49, 36, 255),
    "sel_warm": (96, 61, 43, 255),
    "sel_cool": (46, 54, 70, 255),
    "sel_green": (40, 59, 44, 255),
    "sel_rust": (94, 47, 39, 255),
    # Oak / honey wood ramp
    "wood_0": (59, 37, 29, 255),
    "wood_1": (88, 55, 37, 255),
    "wood_2": (122, 77, 48, 255),
    "wood_3": (156, 102, 62, 255),
    "wood_4": (188, 130, 80, 255),
    "wood_5": (214, 160, 102, 255),
    "wood_6": (235, 192, 134, 255),
    # Floorboard slightly muted honey oak (distinct from bright furniture)
    "floor_seam": (96, 58, 38, 255),
    "floor_dark": (136, 86, 52, 255),
    "floor_mid0": (154, 101, 61, 255),
    "floor_mid1": (162, 108, 66, 255),
    "floor_mid2": (168, 114, 70, 255),
    "floor_mid3": (175, 120, 74, 255),
    "floor_hi": (192, 136, 84, 255),
    "floor_knot": (120, 74, 45, 255),
    # Wallpaper / cream plaster ramp
    "wall_0": (186, 169, 141, 255),
    "wall_1": (208, 192, 162, 255),
    "wall_2": (224, 209, 179, 255),
    "wall_3": (236, 224, 197, 255),
    "wall_4": (247, 239, 218, 255),
    # Linen / cream fabric ramp
    "linen_0": (162, 146, 128, 255),
    "linen_1": (199, 184, 163, 255),
    "linen_2": (226, 215, 196, 255),
    "linen_3": (244, 237, 222, 255),
    "linen_4": (253, 249, 238, 255),
    # Slate-blue bedding & rug ramp (cool contrast against warm oak)
    "blue_0": (44, 56, 74, 255),
    "blue_1": (62, 82, 106, 255),
    "blue_2": (86, 114, 138, 255),
    "blue_3": (120, 150, 171, 255),
    "blue_4": (165, 190, 204, 255),
    "blue_5": (206, 222, 229, 255),
    # Terracotta / warm rust accents
    "rust_0": (104, 47, 41, 255),
    "rust_1": (146, 68, 52, 255),
    "rust_2": (184, 96, 69, 255),
    "rust_3": (214, 132, 95, 255),
    "rust_4": (235, 170, 129, 255),
    # Brass / gold accents
    "gold_0": (135, 92, 40, 255),
    "gold_1": (188, 138, 63, 255),
    "gold_2": (229, 184, 99, 255),
    "gold_3": (250, 224, 150, 255),
    # Botanical green ramp (cool shadows, warm sunlit tips)
    "green_0": (45, 66, 52, 255),
    "green_1": (70, 104, 71, 255),
    "green_2": (110, 146, 86, 255),
    "green_3": (158, 185, 106, 255),
    "green_4": (204, 217, 142, 255),
    # Sky & glass ramp
    "sky_0": (122, 165, 190, 255),
    "sky_1": (160, 198, 215, 255),
    "sky_2": (201, 224, 227, 255),
    "sky_3": (239, 234, 212, 255),
    "sky_4": (252, 244, 214, 255),
    # Curtain rose-taupe ramp
    "curt_0": (112, 82, 74, 255),
    "curt_1": (148, 112, 98, 255),
    "curt_2": (184, 148, 128, 255),
    "curt_3": (214, 184, 160, 255),
    # Books / accents
    "plum_1": (114, 62, 82, 255),
    "plum_2": (152, 88, 106, 255),
    "sage_1": (86, 116, 104, 255),
    "sage_2": (126, 158, 140, 255),
    "lamp_glow": (255, 240, 191, 255),
    "screen_bg": (50, 74, 96, 255),
    "screen_hi": (124, 168, 192, 255),
    "screen_bar": (222, 192, 134, 255),
    # Protagonist canonical palette (consistent with existing candidate identity)
    "hair_0": (44, 29, 36, 255),
    "hair_1": (74, 47, 53, 255),
    "hair_2": (108, 68, 72, 255),
    "hair_3": (156, 98, 91, 255),
    "skin_0": (196, 132, 104, 255),
    "skin_1": (224, 164, 128, 255),
    "skin_2": (244, 200, 160, 255),
    "skin_3": (252, 224, 190, 255),
    "blush": (229, 136, 126, 255),
    "teal_0": (34, 72, 76, 255),
    "teal_1": (48, 104, 106, 255),
    "teal_2": (68, 136, 134, 255),
    "teal_3": (110, 174, 166, 255),
    "pant_0": (38, 38, 48, 255),
    "pant_1": (54, 54, 68, 255),
    "pant_2": (78, 76, 92, 255),
    "shoe_0": (74, 44, 34, 255),
    "shoe_1": (118, 72, 46, 255),
    "shoe_2": (168, 108, 68, 255),
    "ao": (56, 36, 32, 255),
}


def surf(w: int, h: int, fill=None) -> pygame.Surface:
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if fill is not None:
        s.fill(fill)
    return s


def r(s: pygame.Surface, x: int, y: int, w: int, h: int, col) -> None:
    pygame.draw.rect(s, col, (x, y, w, h))


def hl(s: pygame.Surface, x0: int, y: int, x1: int, col) -> None:
    pygame.draw.line(s, col, (x0, y), (x1, y), 1)


def vl(s: pygame.Surface, x: int, y0: int, y1: int, col) -> None:
    pygame.draw.line(s, col, (x, y0), (x, y1), 1)


def px(s: pygame.Surface, x: int, y: int, col) -> None:
    if 0 <= x < s.get_width() and 0 <= y < s.get_height():
        s.set_at((x, y), col)


def box_selout(
    s: pygame.Surface, x: int, y: int, w: int, h: int, fill, lit_edge, dark_edge
) -> None:
    """Filled rectangle with selective outline (lit top/left, dark bottom/right)."""
    r(s, x, y, w, h, fill)
    hl(s, x, y, x + w - 1, lit_edge)
    vl(s, x, y, y + h - 1, lit_edge)
    hl(s, x + 1, y + h - 1, x + w - 1, dark_edge)
    vl(s, x + w - 1, y + 1, y + h - 1, dark_edge)
    px(s, x + w - 1, y + h - 1, C["ink"])


def save_2x(logical: pygame.Surface, path: Path) -> None:
    out = pygame.transform.scale(logical, (logical.get_width() * 2, logical.get_height() * 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(out, str(path))


def check_crisp_alpha(surface: pygame.Surface, label: str) -> None:
    w, h = surface.get_size()
    for y in range(h):
        for x in range(w):
            a = surface.get_at((x, y)).a
            if a not in (0, 255):
                raise AssertionError(f"Anti-aliased pixel alpha={a} in {label} at ({x},{y})")


# ---------------------------------------------------------------------------
# 1. Floorboards, Wallpaper, and Wall Trim Tiles (16x16 logical -> 32x32)
# ---------------------------------------------------------------------------
def build_floorboards() -> None:
    atlas = surf(16 * 16, 16)
    tones = (C["floor_mid0"], C["floor_mid1"], C["floor_mid2"], C["floor_mid3"])
    grain_specs = (
        ((2, 4, 5), (9, 10, 12)),
        ((4, 6, 8), (11, 3, 13)),
        ((1, 9, 4), (7, 12, 11)),
        ((5, 5, 9), (10, 11, 14)),
    )
    for tid in range(16):
        x0 = tid * 16
        tone = tones[tid % 4]
        has_joint = (4 <= tid < 8) or tid >= 12
        has_grain = (8 <= tid < 12) or tid >= 12

        r(atlas, x0, 0, 16, 16, tone)
        # Subtle warm upper bevel & cool recessed bottom groove
        hl(atlas, x0, 0, x0 + 15, C["floor_hi"])
        hl(atlas, x0, 1, x0 + 15, C["floor_mid3"])
        hl(atlas, x0, 14, x0 + 15, C["floor_dark"])
        hl(atlas, x0, 15, x0 + 15, C["floor_seam"])

        # Delicate horizontal wood fibers matching the row tone
        for gx, gy, gw in grain_specs[tid % 4]:
            col = C["floor_mid0"] if tid % 2 else C["floor_dark"]
            hl(atlas, x0 + gx, gy, min(x0 + 15, x0 + gx + gw - 1), col)
        # Soft sunlit sheen band on planks 1 & 2
        if tid % 4 in (1, 3):
            hl(atlas, x0 + 2, 3, x0 + 7, C["floor_hi"])
        if has_grain:
            kx = x0 + (4 + (tid * 3) % 8)
            ky = 7 + (tid % 3)
            px(atlas, kx, ky, C["floor_knot"])
            px(atlas, kx + 1, ky, C["floor_knot"])
            px(atlas, kx, ky + 1, C["floor_dark"])
            hl(atlas, max(x0, kx - 2), ky + 2, min(x0 + 15, kx + 3), C["floor_dark"])
        if has_joint:
            vl(atlas, x0, 1, 14, C["floor_seam"])
            vl(atlas, x0 + 1, 2, 13, C["floor_hi"])
            # Tiny wooden peg nails
            px(atlas, x0 + 2, 3, C["floor_knot"])
            px(atlas, x0 + 2, 12, C["floor_knot"])
            px(atlas, x0 + 14, 3, C["floor_knot"])
            px(atlas, x0 + 14, 12, C["floor_knot"])

    save_2x(atlas, CANDIDATES / "bedroom_candidate_v3_floorboards.png")


def build_wall_fill() -> None:
    atlas = surf(4 * 16, 16)
    for tid in range(4):
        x0 = tid * 16
        r(atlas, x0, 0, 16, 16, C["wall_2"])
        # Classic cozy vertical cream wallpaper stripes
        for sx in (0, 8):
            r(atlas, x0 + sx, 0, 4, 16, C["wall_3"])
            vl(atlas, x0 + sx + 4, 0, 15, C["wall_1"])
        # Subtle woven cross-tick / diamond motif
        if tid in (1, 3):
            px(atlas, x0 + 6, 4, C["wall_0"])
            px(atlas, x0 + 14, 11, C["wall_0"])
        if tid in (0, 2):
            px(atlas, x0 + 2, 10, C["wall_4"])
            px(atlas, x0 + 10, 3, C["wall_4"])
        # Soft diamond damask accent on tile 2
        if tid == 2:
            px(atlas, x0 + 6, 6, C["wall_4"])
            px(atlas, x0 + 5, 7, C["wall_1"])
            px(atlas, x0 + 7, 7, C["wall_1"])
            px(atlas, x0 + 6, 8, C["wall_4"])
        if tid == 3:
            vl(atlas, x0 + 15, 0, 15, C["wall_0"])
    save_2x(atlas, CANDIDATES / "bedroom_candidate_wall_fill.png")


def make_trim_tile(kind: str) -> pygame.Surface:
    t = surf(16, 16, C["wall_2"])
    if kind in ("top", "top_alt"):
        # Cream plaster transition -> oak chair rail -> paneled wainscot -> baseboard -> floor AO
        r(t, 0, 0, 16, 16, C["wall_1"])
        hl(t, 0, 0, 15, C["wall_0"])
        r(t, 0, 1, 16, 2, C["wood_5"])
        hl(t, 0, 1, 15, C["wood_6"])
        r(t, 0, 3, 16, 1, C["wood_3"])
        r(t, 0, 4, 16, 1, C["wood_1"])
        # Cream lower wainscoting panels
        r(t, 0, 5, 16, 7, C["wall_2"])
        r(t, 1, 6, 6, 5, C["wall_3"])
        r(t, 9, 6, 6, 5, C["wall_3"])
        hl(t, 1, 6, 6, C["wall_4"])
        hl(t, 9, 6, 14, C["wall_4"])
        vl(t, 7, 5, 11, C["wall_0"])
        vl(t, 15, 5, 11, C["wall_0"])
        hl(t, 0, 11, 15, C["wall_0"])
        if kind == "top_alt":
            px(t, 4, 8, C["wall_1"])
            px(t, 12, 8, C["wall_1"])
        # Shaded oak baseboard resting on floor seam
        r(t, 0, 12, 16, 1, C["wood_5"])
        r(t, 0, 13, 16, 2, C["wood_3"])
        hl(t, 0, 15, 15, C["ink"])
    elif kind == "left":
        r(t, 0, 0, 16, 16, C["wall_1"])
        vl(t, 0, 0, 15, C["wall_0"])
        r(t, 1, 0, 9, 16, C["wall_2"])
        vl(t, 2, 0, 15, C["wall_3"])
        r(t, 10, 0, 1, 16, C["wall_0"])
        r(t, 11, 0, 1, 16, C["wood_5"])
        r(t, 12, 0, 2, 16, C["wood_3"])
        r(t, 14, 0, 1, 16, C["wood_1"])
        vl(t, 15, 0, 15, C["ink"])
    elif kind == "right":
        r(t, 0, 0, 16, 16, C["wall_1"])
        vl(t, 0, 0, 15, C["ink"])
        r(t, 1, 0, 1, 16, C["wood_1"])
        r(t, 2, 0, 2, 16, C["wood_3"])
        r(t, 4, 0, 1, 16, C["wood_5"])
        r(t, 5, 0, 1, 16, C["wall_0"])
        r(t, 6, 0, 9, 16, C["wall_2"])
        vl(t, 13, 0, 15, C["wall_3"])
        vl(t, 15, 0, 15, C["wall_0"])
    elif kind == "bottom":
        # Rich oak baseboard on top, warm cream lower wall edge
        hl(t, 0, 0, 15, C["ink"])
        r(t, 0, 1, 16, 1, C["wood_4"])
        r(t, 0, 2, 16, 2, C["wood_2"])
        hl(t, 0, 4, 15, C["wood_0"])
        r(t, 0, 5, 16, 9, C["wall_2"])
        r(t, 1, 6, 6, 6, C["wall_3"])
        r(t, 9, 6, 6, 6, C["wall_3"])
        vl(t, 7, 5, 13, C["wall_0"])
        vl(t, 15, 5, 13, C["wall_0"])
        r(t, 0, 14, 16, 2, C["wood_1"])
    elif kind.startswith("corner_"):
        is_top = "top" in kind
        is_left = "left" in kind
        if is_top:
            t.blit(make_trim_tile("top"), (0, 0))
            side = make_trim_tile("left" if is_left else "right")
            if is_left:
                t.blit(side, (0, 0), (0, 0, 15, 16))
                r(t, 11, 1, 5, 4, C["wood_4"])
                hl(t, 11, 1, 15, C["wood_6"])
                r(t, 11, 12, 5, 3, C["wood_3"])
                px(t, 15, 15, C["ink"])
            else:
                t.blit(side, (1, 0), (1, 0, 15, 16))
                r(t, 0, 1, 5, 4, C["wood_4"])
                hl(t, 0, 1, 4, C["wood_6"])
                r(t, 0, 12, 5, 3, C["wood_3"])
                px(t, 0, 15, C["ink"])
        else:
            t.blit(make_trim_tile("bottom"), (0, 0))
            if is_left:
                r(t, 0, 0, 14, 16, C["wall_2"])
                r(t, 11, 0, 1, 16, C["wood_4"])
                r(t, 12, 0, 2, 16, C["wood_2"])
                r(t, 14, 0, 2, 4, C["wood_3"])
                r(t, 14, 14, 2, 2, C["wood_1"])
                px(t, 15, 0, C["ink"])
            else:
                r(t, 2, 0, 14, 16, C["wall_2"])
                r(t, 2, 0, 2, 16, C["wood_2"])
                r(t, 4, 0, 1, 16, C["wood_4"])
                r(t, 0, 0, 2, 4, C["wood_3"])
                r(t, 0, 14, 2, 2, C["wood_1"])
                px(t, 0, 0, C["ink"])
    return t


def build_bedroom_tiles() -> None:
    atlas = surf(8 * 16, 8 * 16)
    # Copy upgraded floorboards into ids 0..7 and 17..24 (used by fallback room too!)
    fb = pygame.transform.scale(
        pygame.image.load(str(CANDIDATES / "bedroom_candidate_v3_floorboards.png")),
        (16 * 16, 16),
    )
    for i in range(8):
        atlas.blit(fb, ((i % 8) * 16, 0), (i * 16, 0, 16, 16))
        j = 17 + i
        atlas.blit(fb, ((j % 8) * 16, (j // 8) * 16), (((i + 4) % 16) * 16, 0, 16, 16))

    trim_order = (
        "top",
        "top_alt",
        "left",
        "right",
        "bottom",
        "corner_top_left",
        "corner_top_right",
        "corner_bottom_left",
        "corner_bottom_right",
    )
    for idx, kind in enumerate(trim_order, start=8):
        atlas.blit(make_trim_tile(kind), ((idx % 8) * 16, (idx // 8) * 16))

    save_2x(atlas, ART / "bedroom_tiles.png")


# ---------------------------------------------------------------------------
# 2. Furniture & Props (exact logical half-res -> 2x nearest-neighbor)
# ---------------------------------------------------------------------------
def draw_bed() -> pygame.Surface:
    s = surf(64, 80)
    # Wooden outer bed frame (clean bottom contact at y=76)
    # Headboard posts with rounded brass finials
    box_selout(s, 4, 2, 5, 16, C["wood_3"], C["wood_5"], C["wood_0"])
    box_selout(s, 55, 2, 5, 16, C["wood_3"], C["wood_5"], C["wood_0"])
    r(s, 5, 1, 3, 2, C["gold_2"])
    px(s, 5, 1, C["gold_3"])
    r(s, 56, 1, 3, 2, C["gold_2"])
    px(s, 56, 1, C["gold_3"])

    # Arched wooden headboard with recessed panel
    r(s, 8, 4, 48, 12, C["wood_2"])
    hl(s, 9, 3, 54, C["wood_5"])
    hl(s, 8, 4, 55, C["wood_6"])
    r(s, 11, 7, 42, 6, C["wood_1"])
    r(s, 12, 8, 40, 4, C["wood_3"])
    hl(s, 12, 8, 51, C["wood_4"])
    for gx in (18, 28, 38, 46):
        vl(s, gx, 8, 11, C["wood_2"])
    hl(s, 8, 14, 55, C["wood_0"])

    # Side rails & mattress cavity
    box_selout(s, 5, 15, 54, 57, C["wood_2"], C["wood_4"], C["ink"])
    r(s, 8, 15, 48, 51, C["linen_2"])
    # Sheet rim ambient occlusion beneath headboard
    hl(s, 8, 15, 55, C["linen_0"])
    hl(s, 8, 16, 55, C["linen_1"])

    # Two plump pillows with creases and soft shadow
    for px0 in (10, 33):
        r(s, px0, 18, 21, 11, C["linen_1"])
        hl(s, px0 + 1, 17, px0 + 19, C["linen_4"])
        r(s, px0 + 1, 18, 19, 8, C["linen_3"])
        r(s, px0 + 2, 19, 14, 4, C["linen_4"])
        # Dimple / fold creases
        hl(atlas := s, px0 + 3, 24, px0 + 8, C["linen_2"])
        hl(atlas, px0 + 12, 23, px0 + 17, C["linen_1"])
        hl(atlas, px0 + 1, 27, px0 + 19, C["linen_0"])
        px(s, px0, 28, C["linen_0"])
        px(s, px0 + 20, 28, C["linen_0"])

    # Crisp turned-down ivory top sheet
    r(s, 8, 29, 48, 7, C["linen_3"])
    hl(s, 9, 29, 54, C["linen_4"])
    hl(s, 8, 35, 55, C["linen_0"])
    # Slight organic fold shadow across turned-down edge
    r(s, 8, 36, 48, 2, C["blue_0"])
    hl(s, 14, 34, 24, C["linen_1"])
    hl(s, 36, 33, 47, C["linen_1"])

    # Slate-blue quilted duvet with soft folds & stitched grid
    r(s, 8, 37, 48, 29, C["blue_2"])
    hl(s, 8, 37, 55, C["blue_4"])
    r(s, 9, 38, 46, 3, C["blue_3"])
    # Diagonal soft quilt stitching (ordered pattern, peaceful)
    for y in range(42, 62, 5):
        for x in range(11, 53, 8):
            off = 4 if ((y // 5) % 2) else 0
            if x + off < 54:
                px(s, x + off, y, C["blue_1"])
                px(s, x + off + 1, y + 1, C["blue_3"])
    # Natural duvet crease highlights on left, cool shade on right
    r(s, 9, 42, 6, 16, C["blue_3"])
    hl(s, 10, 44, 13, C["blue_4"])
    r(s, 49, 40, 6, 22, C["blue_1"])
    vl(s, 54, 38, 65, C["blue_0"])

    # Folded terracotta knit throw blanket across the foot
    r(s, 8, 54, 48, 10, C["rust_2"])
    hl(s, 8, 54, 55, C["rust_4"])
    hl(s, 8, 55, 55, C["rust_3"])
    for x in range(10, 54, 4):
        vl(s, x, 56, 61, C["rust_1"])
        px(s, x + 1, 57, C["rust_3"])
    hl(s, 8, 62, 55, C["rust_1"])
    hl(s, 8, 63, 55, C["rust_0"])

    # Bottom mattress skirt showing subtly above footboard
    r(s, 8, 64, 48, 3, C["blue_0"])
    hl(s, 8, 65, 55, C["linen_1"])

    # Detailed oak footboard with beveled cap & stubby legs
    box_selout(s, 4, 66, 56, 7, C["wood_3"], C["wood_5"], C["wood_0"])
    hl(s, 6, 67, 57, C["wood_6"])
    r(s, 8, 69, 48, 2, C["wood_2"])
    for lx in (6, 52):
        r(s, lx, 73, 6, 4, C["wood_1"])
        vl(s, lx, 73, 75, C["wood_3"])
        hl(s, lx, 76, lx + 5, C["ink"])
        vl(s, lx + 5, 73, 76, C["ink"])
    # Vertical side wood highlight
    vl(s, 6, 16, 65, C["wood_4"])
    vl(s, 57, 16, 65, C["wood_1"])
    return s


def draw_desk() -> pygame.Surface:
    s = surf(80, 64)
    # Beveled warm oak tabletop (y=10..44)
    box_selout(s, 4, 10, 72, 34, C["wood_3"], C["wood_6"], C["wood_0"])
    r(s, 6, 12, 68, 29, C["wood_4"])
    hl(s, 6, 12, 73, C["wood_5"])
    # Subtle horizontal wood grain planks
    for gy, gx0, gx1 in ((16, 8, 28), (22, 42, 70), (29, 9, 25), (36, 30, 58)):
        hl(s, gx0, gy, gx1, C["wood_3"])
    hl(s, 5, 42, 74, C["wood_2"])
    hl(s, 5, 43, 74, C["wood_0"])

    # Clean quiet monitor/laptop tucked neatly to the top-left (x=7..31)
    r(s, 7, 13, 21, 13, C["ink"])
    r(s, 8, 14, 19, 10, C["blue_0"])
    r(s, 9, 15, 17, 8, C["screen_bg"])
    hl(s, 10, 16, 19, C["screen_hi"])
    r(s, 9, 22, 17, 1, C["blue_1"])
    r(s, 11, 22, 4, 1, C["screen_bar"])
    px(s, 23, 22, C["gold_2"])
    # Monitor stand & compact keyboard along lower-left
    r(s, 15, 25, 5, 3, C["blue_1"])
    r(s, 12, 27, 11, 2, C["blue_0"])
    box_selout(s, 7, 30, 18, 5, C["linen_2"], C["linen_4"], C["blue_0"])
    for ky in (31, 33):
        for kx in range(9, 23, 2):
            px(s, kx, ky, C["blue_1"])
    # Mousepad & mouse tucked neatly beside keyboard
    r(s, 27, 30, 6, 5, C["blue_1"])
    r(s, 29, 31, 2, 3, C["linen_3"])
    # Warm empty tabletop zone on center-right reserved cleanly for open_notebook & lamp detail props!
    # Tiny pencil cup on back-right corner (behind lamp)
    r(s, 67, 13, 6, 7, C["rust_1"])
    r(s, 68, 13, 4, 6, C["rust_2"])
    vl(s, 68, 10, 12, C["gold_2"])
    vl(s, 70, 9, 12, C["sage_2"])
    vl(s, 71, 11, 12, C["blue_4"])

    # Desk apron, drawers, and shaded leg recess (y=44..61)
    r(s, 6, 44, 68, 5, C["wood_2"])
    hl(s, 6, 44, 73, C["wood_0"])
    # Left & right drawer pedestals
    for dx in (6, 52):
        box_selout(s, dx, 45, 22, 14, C["wood_2"], C["wood_4"], C["ink"])
        # Top drawer
        r(s, dx + 2, 47, 18, 4, C["wood_1"])
        r(s, dx + 3, 47, 16, 3, C["wood_3"])
        r(s, dx + 9, 48, 4, 1, C["gold_2"])
        # Bottom drawer
        r(s, dx + 2, 53, 18, 4, C["wood_1"])
        r(s, dx + 3, 53, 16, 3, C["wood_3"])
        r(s, dx + 9, 54, 4, 1, C["gold_2"])
    # Deep central knee cavity
    r(s, 28, 49, 24, 10, C["wood_0"])
    r(s, 29, 50, 22, 2, C["ao"])
    # Sturdy outer feet grounded at y=60
    for lx in (6, 24, 52, 70):
        r(s, lx, 59, 4, 3, C["wood_1"])
        hl(s, lx, 61, lx + 3, C["ink"])
    return s


def draw_bookshelf() -> pygame.Surface:
    s = surf(64, 64)
    # Overhanging oak cornice crown
    box_selout(s, 2, 3, 60, 5, C["wood_4"], C["wood_6"], C["wood_1"])
    hl(s, 3, 4, 60, C["wood_5"])
    hl(s, 3, 7, 60, C["wood_0"])

    # Main bookcase cabinet body
    box_selout(s, 4, 8, 56, 51, C["wood_2"], C["wood_4"], C["ink"])
    r(s, 7, 10, 50, 44, C["ao"])

    # Three deep shelves
    for sy in (24, 39, 53):
        r(s, 5, sy, 54, 3, C["wood_3"])
        hl(s, 5, sy, 58, C["wood_5"])
        hl(s, 5, sy + 2, 58, C["wood_0"])

    def book(x: int, base_y: int, w: int, h: int, col, hi, band=True) -> None:
        r(s, x, base_y - h, w, h, col)
        vl(s, x, base_y - h, base_y - 1, hi)
        vl(s, x + w - 1, base_y - h, base_y - 1, C["ink"])
        hl(s, x, base_y - h, x + w - 1, C["linen_2"])
        if band and h >= 8:
            hl(s, x + 1, base_y - h + 2, x + w - 2, C["gold_2"])
            hl(s, x + 1, base_y - 3, x + w - 2, C["gold_1"])

    # Shelf 1 (top, base y=24) — varied books + small gap on right
    book(8, 24, 5, 11, C["rust_2"], C["rust_3"])
    book(13, 24, 6, 13, C["blue_2"], C["blue_3"])
    book(19, 24, 4, 9, C["gold_1"], C["gold_2"])
    book(23, 24, 5, 12, C["green_2"], C["green_3"])
    book(28, 24, 6, 11, C["plum_1"], C["plum_2"])
    # Gently leaning cream book
    for i in range(9):
        px_off = i // 3
        r(s, 35 + px_off, 23 - i, 4, 1, C["linen_2"])
        px(s, 35 + px_off + 3, 23 - i, C["ink"])
        px(s, 35 + px_off, 23 - i, C["linen_4"])
    # Little brass bookend + tiny potted succulent
    r(s, 43, 21, 2, 3, C["gold_1"])
    r(s, 48, 19, 6, 5, C["linen_2"])
    hl(s, 48, 19, 53, C["linen_4"])
    r(s, 49, 16, 4, 3, C["green_2"])
    px(s, 50, 15, C["green_3"])
    px(s, 52, 16, C["green_3"])

    # Shelf 2 (middle, base y=39) — unmistakable EMPTY SPACE in the middle!
    book(8, 39, 6, 12, C["blue_1"], C["blue_3"])
    book(14, 39, 5, 10, C["rust_1"], C["rust_2"])
    book(19, 39, 6, 13, C["sage_1"], C["sage_2"])
    # Empty gap x=25..35 ("One space is empty.")
    hl(s, 26, 38, 34, C["wood_1"])
    book(35, 39, 5, 11, C["plum_1"], C["plum_2"])
    book(40, 39, 6, 12, C["gold_1"], C["gold_2"])
    book(46, 39, 5, 9, C["blue_2"], C["blue_4"])
    book(51, 39, 5, 12, C["rust_2"], C["rust_3"])

    # Shelf 3 (bottom, base y=53) — horizontal stacked books, storage box, small vase
    r(s, 9, 49, 14, 4, C["blue_2"])
    hl(s, 9, 49, 22, C["blue_4"])
    r(s, 10, 45, 12, 4, C["rust_2"])
    hl(s, 10, 45, 21, C["rust_4"])
    # Woven cream/wood storage basket
    r(s, 26, 43, 16, 10, C["linen_1"])
    r(s, 27, 44, 14, 8, C["linen_2"])
    hl(s, 26, 43, 41, C["linen_4"])
    for wy in (46, 49):
        hl(s, 27, wy, 40, C["linen_0"])
    r(s, 32, 46, 4, 2, C["wood_1"])
    # Small ceramic vase
    r(s, 47, 45, 6, 8, C["sage_1"])
    r(s, 48, 43, 4, 3, C["sage_2"])
    hl(s, 48, 46, 51, C["linen_3"])

    # Plinth base resting cleanly at y=61
    r(s, 3, 56, 58, 4, C["wood_1"])
    hl(s, 3, 56, 60, C["wood_3"])
    hl(s, 3, 59, 60, C["ink"])
    for lx in (6, 52):
        r(s, lx, 60, 6, 2, C["wood_0"])
        hl(s, lx, 61, lx + 5, C["ink"])
    return s


def draw_nightstand() -> pygame.Surface:
    s = surf(48, 48)
    # Beveled tabletop (leaves top surface clean for alarm clock!)
    box_selout(s, 4, 5, 40, 14, C["wood_3"], C["wood_6"], C["wood_0"])
    r(s, 6, 7, 36, 9, C["wood_4"])
    hl(s, 7, 8, 28, C["wood_5"])
    hl(s, 18, 12, 38, C["wood_3"])
    # Scalloped warm linen runner / doily centered beneath alarm clock
    r(s, 12, 9, 24, 6, C["linen_2"])
    r(s, 14, 8, 20, 8, C["linen_2"])
    hl(s, 15, 8, 32, C["linen_4"])
    hl(s, 14, 15, 33, C["linen_0"])
    for sx in (13, 17, 21, 25, 29, 33):
        px(s, sx, 16, C["linen_1"])
        px(s, sx, 7, C["linen_3"])
    r(s, 15, 10, 18, 4, C["linen_3"])

    # Cabinet front with two recessed drawers
    box_selout(s, 6, 19, 36, 22, C["wood_2"], C["wood_4"], C["ink"])
    for dy in (21, 31):
        r(s, 9, dy, 30, 8, C["wood_1"])
        r(s, 10, dy + 1, 28, 6, C["wood_3"])
        hl(s, 10, dy + 1, 37, C["wood_4"])
        # Brass pull knob with glint
        r(s, 22, dy + 3, 4, 2, C["gold_1"])
        px(s, 22, dy + 3, C["gold_3"])
    # Slight half-open hint on top drawer (matches "A drawer is half open.")
    hl(s, 9, 28, 38, C["ink"])
    hl(s, 10, 29, 37, C["wood_4"])

    # Short sturdy legs grounded at y=44
    for lx in (8, 34):
        r(s, lx, 41, 6, 4, C["wood_1"])
        vl(s, lx, 41, 43, C["wood_3"])
        hl(s, lx, 44, lx + 5, C["ink"])
    return s


def draw_chair() -> pygame.Surface:
    s = surf(48, 48)
    # Curved oak backrest slats (y=4..22)
    box_selout(s, 9, 4, 30, 18, C["wood_2"], C["wood_5"], C["wood_0"])
    r(s, 11, 6, 26, 14, C["wood_3"])
    hl(s, 11, 6, 36, C["wood_6"])
    # Recessed decorative horizontal wood slats
    for sy in (9, 13, 17):
        hl(s, 13, sy, 34, C["wood_1"])
        hl(s, 13, sy + 1, 34, C["wood_4"])
    # Vertical posts flanking backrest
    r(s, 9, 4, 4, 19, C["wood_2"])
    vl(s, 10, 5, 21, C["wood_5"])
    r(s, 35, 4, 4, 19, C["wood_2"])
    vl(s, 38, 5, 21, C["wood_0"])

    # Seat frame with plush slate-teal fabric cushion
    box_selout(s, 7, 22, 34, 15, C["wood_3"], C["wood_5"], C["ink"])
    r(s, 10, 24, 28, 10, C["blue_2"])
    hl(s, 11, 24, 36, C["blue_4"])
    r(s, 11, 25, 26, 4, C["blue_3"])
    # Cushion tufting dots
    px(s, 18, 29, C["blue_1"])
    px(s, 30, 29, C["blue_1"])
    hl(s, 10, 33, 37, C["blue_0"])

    # Front oak legs & cross stretcher grounded at y=44
    for lx in (9, 34):
        r(s, lx, 37, 5, 7, C["wood_1"])
        vl(s, lx, 37, 42, C["wood_3"])
        hl(s, lx, 43, lx + 4, C["ink"])
    r(s, 14, 40, 20, 2, C["wood_0"])
    hl(s, 14, 40, 33, C["wood_2"])
    return s


def draw_wardrobe() -> pygame.Surface:
    s = surf(48, 80)
    # Overhanging crown molding
    box_selout(s, 3, 2, 42, 6, C["wood_4"], C["wood_6"], C["wood_1"])
    hl(s, 4, 3, 43, C["wood_5"])
    hl(s, 4, 7, 43, C["wood_0"])

    # Main tall cabinet
    box_selout(s, 5, 8, 38, 63, C["wood_2"], C["wood_4"], C["ink"])
    # Double recessed paneled doors
    for idx, dx in enumerate((7, 25)):
        r(s, dx, 11, 16, 47, C["wood_3"] if idx == 0 else C["wood_2"])
        hl(s, dx, 11, dx + 15, C["wood_5"] if idx == 0 else C["wood_4"])
        vl(s, dx, 11, 57, C["wood_5"] if idx == 0 else C["wood_4"])
        vl(s, dx + 15, 11, 57, C["wood_0"])
        hl(s, dx, 57, dx + 15, C["wood_0"])
        # Upper and lower inner door moldings
        for py0, ph in ((14, 20), (37, 17)):
            r(s, dx + 3, py0, 10, ph, C["wood_1"])
            r(s, dx + 4, py0 + 1, 8, ph - 2, C["wood_4"] if idx == 0 else C["wood_3"])
            hl(s, dx + 4, py0 + 1, dx + 11, C["wood_5"] if idx == 0 else C["wood_4"])
            vl(s, dx + 7, py0 + 4, py0 + ph - 4, C["wood_2"])
    # Center seam & antique brass handles + keyhole
    vl(s, 23, 10, 58, C["ink"])
    vl(s, 24, 10, 58, C["wood_0"])
    r(s, 20, 32, 2, 5, C["gold_2"])
    px(s, 20, 32, C["gold_3"])
    r(s, 26, 32, 2, 5, C["gold_2"])
    px(s, 26, 32, C["gold_3"])
    px(s, 26, 39, C["ink"])

    # Lower full-width storage drawer
    r(s, 7, 60, 34, 8, C["wood_1"])
    r(s, 8, 61, 32, 6, C["wood_3"])
    hl(s, 8, 61, 39, C["wood_4"])
    r(s, 15, 63, 4, 2, C["gold_2"])
    r(s, 29, 63, 4, 2, C["gold_2"])

    # Plinth base grounded at y=75
    r(s, 4, 70, 40, 4, C["wood_1"])
    hl(s, 4, 70, 43, C["wood_3"])
    hl(s, 4, 73, 43, C["ink"])
    for lx in (6, 36):
        r(s, lx, 74, 6, 3, C["wood_0"])
        hl(s, lx, 76, lx + 5, C["ink"])
    return s


def draw_window() -> pygame.Surface:
    s = surf(80, 48)
    # Curtain rod & brass finials
    r(s, 2, 2, 76, 3, C["wood_2"])
    hl(s, 2, 2, 77, C["wood_5"])
    for fx in (1, 77):
        r(s, fx, 1, 2, 5, C["gold_2"])
        px(s, fx, 1, C["gold_3"])

    # Outer oak casing
    box_selout(s, 7, 4, 66, 36, C["wood_3"], C["wood_5"], C["ink"])
    # Sky pane (y=7..36, x=15..64) with ordered Bayer-ish horizontal morning gradient
    for y in range(7, 36):
        for x in range(15, 65):
            t = (y - 7) / 28.0
            if t < 0.28:
                col = C["sky_1"] if ((x + y) % 2 == 0 or t < 0.16) else C["sky_2"]
            elif t < 0.58:
                col = C["sky_2"] if ((x + y) % 2 == 0 or t < 0.44) else C["sky_3"]
            else:
                col = C["sky_3"] if ((x + y) % 2 == 0 or t < 0.78) else C["sky_4"]
            px(s, x, y, col)

    # Soft morning clouds
    for cx, cy, cw in ((22, 13, 12), (46, 11, 14)):
        r(s, cx, cy, cw, 4, C["linen_4"])
        r(s, cx + 2, cy - 2, cw - 5, 3, C["linen_4"])
        hl(s, cx + 1, cy + 3, cx + cw - 2, C["sky_2"])

    # Distant peaceful skyline (trees + soft warm roofline silhouette)
    r(s, 15, 29, 50, 7, C["sage_2"])
    for rx, rh in ((17, 5), (21, 7), (25, 4), (48, 6), (53, 8), (58, 5)):
        r(s, rx, 29 - rh, 6, rh, C["sage_1"])
        r(s, rx + 1, 29 - rh, 3, 2, C["green_3"])
    r(s, 33, 27, 11, 9, C["curt_2"])
    hl(s, 32, 26, 44, C["rust_1"])
    hl(s, 34, 25, 42, C["rust_2"])

    # Crisp wooden mullions & glass specular diagonal streaks
    for i in range(8):
        px(s, 20 + i, 18 - i, C["linen_4"])
        px(s, 45 + i, 19 - i, C["linen_4"])
    r(s, 39, 7, 3, 29, C["wood_4"])
    vl(s, 39, 7, 35, C["wood_5"])
    vl(s, 41, 7, 35, C["wood_1"])
    r(s, 15, 22, 50, 3, C["wood_4"])
    hl(s, 15, 22, 64, C["wood_6"])
    hl(s, 15, 24, 64, C["wood_1"])

    # Pleated linen-rose curtains tied left & right
    for side in (0, 1):
        cx0 = 7 if side == 0 else 61
        for y in range(5, 39):
            pinch = 3 if 21 <= y <= 27 else (2 if 18 <= y <= 30 else 0)
            if side == 0:
                w = 12 - pinch
                r(s, cx0, y, w, 1, C["curt_2"])
                vl(s, cx0 + 2, y, y, C["curt_3"])
                vl(s, cx0 + 5, y, y, C["curt_1"])
                vl(s, cx0 + w - 1, y, y, C["curt_0"])
            else:
                w = 12 - pinch
                sx = cx0 + (12 - w)
                r(s, sx, y, w, 1, C["curt_2"])
                vl(s, sx + 1, y, y, C["curt_0"])
                vl(s, sx + 5, y, y, C["curt_1"])
                vl(s, sx + w - 2, y, y, C["curt_3"])
        # Gold tie-back ribbon
        ty = 24
        tx = 7 if side == 0 else 64
        r(s, tx, ty, 9, 2, C["gold_2"])
        hl(s, tx, ty, tx + 8, C["gold_3"])

    # Broad shaded oak window sill
    box_selout(s, 4, 38, 72, 6, C["wood_4"], C["wood_6"], C["ink"])
    r(s, 6, 43, 68, 2, C["wood_1"])
    hl(s, 6, 44, 73, C["ink"])
    return s


def draw_picture_frame() -> pygame.Surface:
    """Wall-mounted 32x32 logical (64x64) preview matching the zoomed photo."""
    s = surf(32, 32)
    box_selout(s, 2, 2, 28, 26, C["wood_3"], C["wood_6"], C["ink"])
    r(s, 4, 4, 24, 22, C["wood_1"])
    r(s, 5, 5, 22, 20, C["gold_1"])
    hl(s, 5, 5, 26, C["gold_3"])
    r(s, 6, 6, 20, 18, C["linen_3"])
    hl(s, 6, 23, 25, C["linen_0"])

    # Faded warm-afternoon park backdrop
    r(s, 7, 7, 18, 6, C["sky_2"])
    r(s, 7, 13, 18, 4, C["sky_3"])
    r(s, 7, 17, 18, 6, C["sage_2"])
    hl(s, 7, 22, 24, C["sage_1"])

    # Right figure: CLEARLY TALLER girl (muted silhouette, face softly smudged/faded)
    r(s, 17, 9, 5, 1, C["blue_0"])
    r(s, 16, 10, 7, 7, C["blue_0"])
    r(s, 15, 16, 9, 7, C["curt_2"])
    r(s, 18, 16, 3, 2, C["linen_2"])
    r(s, 17, 11, 5, 4, C["skin_1"])
    r(s, 17, 11, 5, 1, C["blue_1"])
    # Organic dusty smudge across center of face (leaves subtle warm rim)
    r(s, 18, 12, 3, 2, C["linen_2"])
    px(s, 17, 12, C["wall_1"])
    px(s, 21, 13, C["wall_1"])
    px(s, 19, 13, C["linen_3"])
    px(s, 20, 12, C["linen_4"])
    px(s, 18, 14, C["linen_1"])
    px(s, 20, 14, C["wall_2"])

    # Left figure: SMALLER child boy MC (rounded messy brown hair, teal hoodie)
    px(s, 11, 13, C["hair_0"])
    r(s, 10, 14, 3, 1, C["hair_0"])
    px(s, 11, 14, C["hair_2"])
    r(s, 9, 15, 5, 1, C["hair_0"])
    px(s, 10, 15, C["hair_2"])
    px(s, 12, 15, C["hair_2"])
    r(s, 9, 16, 5, 2, C["hair_0"])
    r(s, 10, 16, 3, 3, C["skin_2"])
    px(s, 10, 17, C["hair_0"])
    px(s, 12, 17, C["hair_0"])
    r(s, 9, 19, 5, 4, C["teal_2"])
    r(s, 11, 19, 1, 4, C["linen_3"])

    px(s, 23, 8, C["linen_4"])
    px(s, 14, 9, C["linen_3"])
    px(s, 22, 20, C["linen_3"])
    px(s, 8, 8, C["linen_4"])
    px(s, 9, 7, C["linen_4"])
    for cx, cy in ((2, 2), (29, 2), (2, 27), (29, 27)):
        s.set_at((cx, cy), (0, 0, 0, 0))
    return s


def draw_picture_frame_zoom() -> pygame.Surface:
    """Dedicated 112x112 logical (224x224) integer-2x zoomed photograph.

    Shows the child version of the teenage boy MC beside a clearly taller girl
    whose face is obscured/worn away by pale dust and aged paper scuffs.
    """
    s = surf(112, 112)
    box_selout(s, 2, 2, 108, 108, C["wood_3"], C["wood_6"], C["ink"])
    r(s, 6, 6, 100, 100, C["wood_2"])
    r(s, 8, 8, 96, 96, C["wood_1"])
    r(s, 10, 10, 92, 92, C["gold_1"])
    hl(s, 10, 10, 101, C["gold_3"])
    vl(s, 10, 10, 101, C["gold_2"])
    hl(s, 11, 101, 101, C["gold_0"])
    vl(s, 101, 11, 101, C["gold_0"])
    r(s, 13, 13, 86, 86, C["linen_3"])
    hl(s, 13, 13, 98, C["linen_4"])
    hl(s, 13, 98, 98, C["linen_1"])
    r(s, 19, 19, 74, 74, C["wood_0"])

    # Clip everything inside the photo mat opening so grass/bushes never spill over border
    s.set_clip(pygame.Rect(20, 20, 72, 72))

    for y in range(20, 92):
        if y < 32:
            col = C["sky_1"]
        elif y < 44:
            col = C["sky_2"]
        elif y < 56:
            col = C["sky_3"]
        elif y < 65:
            col = C["linen_3"]
        else:
            col = C["sage_2"] if y < 78 else C["sage_1"]
        hl(s, 20, y, 91, col)

    r(s, 24, 28, 16, 4, C["linen_4"])
    r(s, 27, 25, 9, 3, C["linen_4"])
    for cx, cy, rx, ry, col in (
        (26, 64, 11, 9, C["green_2"]),
        (43, 62, 10, 8, C["sage_1"]),
        (82, 61, 12, 10, C["sage_1"]),
    ):
        pygame.draw.ellipse(s, col, (cx - rx, cy - ry, rx * 2, ry * 2))
    r(s, 20, 69, 72, 23, C["green_1"])
    hl(s, 20, 69, 91, C["green_2"])
    r(s, 20, 73, 72, 2, C["linen_1"])
    hl(s, 20, 73, 91, C["linen_3"])
    for post_x in (23, 52, 86):
        r(s, post_x, 71, 3, 21, C["linen_1"])

    for y in range(20, 42):
        hl(s, 83 + (y - 20) // 3, y, 91, C["linen_2"])
    for dx, dy in (
        (54, 24), (80, 29), (86, 36), (82, 23), (88, 43), (86, 54), (56, 30),
    ):
        px(s, dx, dy, C["linen_3"])

    # --- RIGHT FIGURE: TALLER / OLDER GIRL (head y=24..54, body y=58..91) ---
    r(s, 58, 56, 24, 5, C["sel_cool"])
    r(s, 54, 59, 32, 5, C["sel_cool"])
    r(s, 52, 63, 36, 29, C["sel_cool"])
    r(s, 57, 58, 26, 5, C["curt_1"])
    r(s, 54, 62, 32, 30, C["curt_1"])
    r(s, 54, 62, 13, 30, C["curt_2"])
    vl(s, 54, 63, 91, C["curt_3"])
    hl(s, 58, 58, 82, C["curt_3"])
    vl(s, 59, 72, 91, C["curt_0"])
    vl(s, 81, 72, 91, C["curt_0"])
    r(s, 65, 58, 10, 9, C["linen_2"])
    hl(s, 65, 67, 74, C["curt_0"])
    r(s, 67, 61, 2, 2, C["blue_0"])
    r(s, 71, 61, 2, 2, C["blue_0"])
    r(s, 69, 62, 2, 2, C["blue_1"])
    vl(s, 68, 64, 66, C["blue_0"])
    vl(s, 71, 64, 66, C["blue_0"])
    # Natural skin oval and neck first (warm, faded memory tone — NO cutout mask!)
    r(s, 66, 51, 8, 8, C["skin_0"])
    hl(s, 66, 52, 73, C["linen_0"])
    pygame.draw.ellipse(s, C["skin_1"], (59, 32, 22, 22))
    pygame.draw.ellipse(s, C["skin_2"], (60, 33, 20, 19))
    hl(s, 65, 52, 74, C["skin_0"])

    # Soft navy hair framing cheeks & parted forehead bangs drawn OVER the skin
    pygame.draw.ellipse(s, C["blue_0"], (55, 24, 30, 29))
    pygame.draw.ellipse(s, C["sel_cool"], (57, 26, 26, 25))
    r(s, 55, 36, 7, 28, C["blue_0"])
    r(s, 56, 37, 5, 26, C["sel_cool"])
    r(s, 78, 36, 7, 28, C["blue_0"])
    r(s, 78, 37, 5, 26, C["sel_cool"])
    r(s, 59, 27, 22, 8, C["blue_1"])
    hl(s, 62, 29, 76, C["blue_2"])
    # Re-carve natural face opening beneath her bangs & between cheek locks
    pygame.draw.ellipse(s, C["skin_1"], (60, 34, 20, 20))
    pygame.draw.ellipse(s, C["skin_2"], (61, 35, 18, 17))
    # Subtle side hair strands hugging temples and soft fringe wisps
    r(s, 59, 33, 3, 18, C["sel_cool"])
    r(s, 78, 33, 3, 18, C["sel_cool"])
    r(s, 60, 33, 20, 3, C["blue_0"])
    for fx, fh in ((62, 3), (65, 2), (68, 4), (72, 2), (75, 3)):
        r(s, fx, 35, 2, fh, C["sel_cool"])
    hl(s, 66, 52, 73, C["skin_0"])
    # Faint warm blush/shadow hints under the smudge so a face feels worn away, not cut out
    hl(s, 62, 46, 64, C["skin_1"])
    hl(s, 75, 46, 77, C["skin_1"])

    # Natural feathered dust smudge & faded emulsion using ordered 4x4 Bayer dithering
    bayer4 = (
        (0, 8, 2, 10),
        (12, 4, 14, 6),
        (3, 11, 1, 9),
        (15, 7, 13, 5),
    )
    hair_cols = {C["blue_0"], C["sel_cool"], C["blue_1"], C["blue_2"]}
    skin_cols = {C["skin_0"], C["skin_1"], C["skin_2"], C["skin_3"]}
    # Softly wash out hair/skin/neck tones into warm aged parchment & dust (no hard oval!)
    for y in range(28, 59):
        for x in range(54, 86):
            cur = s.get_at((x, y))
            col = (cur.r, cur.g, cur.b, cur.a)
            u = (x - 70.5) * 0.88 + (y - 42.5) * 0.47
            v = -(x - 70.5) * 0.47 + (y - 42.5) * 0.88
            w_main = 0.96 - math.hypot((x - 69.5) / 10.0, (y - 42.0) / 8.6)
            w_left = 0.74 - math.hypot((x - 65.0) / 6.4, (y - 39.8) / 5.2)
            w_right = 0.78 - math.hypot((x - 73.8) / 7.2, (y - 44.8) / 6.2)
            w_rub = 0.64 - math.hypot(u / 11.2, v / 3.4)
            strength = max(w_main, w_left, w_right, w_rub)
            strength += (
                0.08 * math.sin(x * 0.44 + y * 0.27)
                + 0.06 * math.cos(y * 0.56 - x * 0.21)
            )
            # Subtle horizontal smudge streaking like a thumb rub across old ink
            if y in (40, 41, 44, 47):
                strength += 0.05
            elif y in (39, 43):
                strength -= 0.03
            t = max(0.0, min(1.0, (strength - 0.08) / 0.66))
            if t <= 0.0:
                continue
            b = (bayer4[y & 3][x & 3] + 0.5) / 16.0
            if col in skin_cols:
                if t < 0.22:
                    out = C["skin_1"] if t > b * 0.28 else col
                elif t < 0.44:
                    f = (t - 0.22) / 0.22
                    out = C["wall_1"] if f > b else C["skin_1"]
                elif t < 0.68:
                    f = (t - 0.44) / 0.24
                    out = C["wall_2"] if f > b else C["wall_1"]
                elif t < 0.86:
                    f = (t - 0.68) / 0.18
                    out = C["linen_2"] if f > b else C["wall_3"]
                else:
                    out = C["linen_2"] if ((x * 2 + y) % 3 == 0) else C["linen_3"]
                s.set_at((x, y), out)
            elif col in hair_cols:
                if t < 0.26:
                    continue
                elif t < 0.46:
                    f = (t - 0.26) / 0.20
                    out = C["blue_1"] if f > b else col
                elif t < 0.66:
                    f = (t - 0.46) / 0.20
                    out = C["linen_0"] if f > b else C["blue_1"]
                else:
                    f = (t - 0.66) / 0.34
                    out = C["linen_1"] if f > b else C["linen_0"]
                s.set_at((x, y), out)
            elif col == C["linen_0"]:
                if t > 0.35 and (t - 0.35) / 0.65 > b:
                    s.set_at((x, y), C["linen_2"])

    # Delicate aged paper wear streaks & sparse dust specks (never harsh white bands)
    for sx, sy, sw, col in (
        (61, 40, 7, C["wall_1"]),
        (69, 41, 8, C["linen_2"]),
        (63, 44, 10, C["wall_2"]),
        (65, 48, 8, C["wall_1"]),
    ):
        hl(s, sx, sy, sx + sw - 1, col)
    for dx, dy, col in (
        (64, 37, C["wall_0"]), (72, 38, C["linen_4"]), (67, 42, C["wall_1"]),
        (75, 45, C["linen_4"]), (62, 47, C["wall_0"]), (71, 49, C["linen_1"]),
        (58, 34, C["linen_3"]), (82, 33, C["linen_3"]), (84, 41, C["linen_3"]),
        (74, 28, C["linen_2"]), (61, 26, C["linen_2"]), (55, 52, C["linen_3"]),
        (81, 56, C["linen_3"]), (86, 74, C["linen_2"]), (76, 78, C["linen_3"]),
        (66, 84, C["linen_2"]), (24, 24, C["linen_3"]), (49, 28, C["linen_2"]),
        (87, 25, C["linen_3"]),
    ):
        px(s, dx, dy, col)
    # Soft diagonal light sheen in upper-right corner glass
    for i in range(14):
        px(s, 78 + i, 20 + i, C["linen_3"])
        if i % 3 == 0:
            px(s, 79 + i, 20 + i, C["linen_4"])

    # --- LEFT FIGURE: CHILD VERSION OF TEENAGE BOY MC (shorter, head y=47..69) ---
    r(s, 29, 72, 18, 4, C["hair_0"])
    r(s, 26, 75, 24, 17, C["hair_0"])
    r(s, 28, 74, 20, 18, C["teal_1"])
    r(s, 28, 74, 8, 18, C["teal_2"])
    vl(s, 28, 75, 91, C["teal_3"])
    hl(s, 30, 74, 46, C["teal_3"])
    r(s, 35, 73, 6, 19, C["linen_3"])
    hl(s, 35, 73, 40, C["linen_4"])
    vl(s, 33, 75, 81, C["linen_2"])
    vl(s, 42, 75, 81, C["linen_2"])
    r(s, 35, 69, 6, 5, C["skin_1"])
    hl(s, 35, 69, 40, C["skin_0"])

    pygame.draw.ellipse(s, C["hair_0"], (25, 48, 25, 22))
    pygame.draw.ellipse(s, C["hair_1"], (27, 50, 21, 18))
    r(s, 24, 54, 3, 4, C["hair_0"])
    px(s, 25, 55, C["hair_1"])
    r(s, 48, 53, 3, 4, C["hair_0"])
    px(s, 49, 54, C["hair_1"])
    r(s, 33, 46, 5, 3, C["hair_0"])
    r(s, 34, 47, 4, 2, C["hair_2"])
    pygame.draw.ellipse(s, C["skin_2"], (29, 55, 17, 15))
    hl(s, 32, 69, 42, C["skin_1"])
    hl(s, 31, 56, 43, C["skin_1"])
    r(s, 28, 50, 19, 7, C["hair_2"])
    r(s, 28, 55, 4, 4, C["hair_2"])
    r(s, 35, 55, 4, 4, C["hair_2"])
    r(s, 43, 55, 4, 4, C["hair_2"])
    hl(s, 31, 52, 35, C["hair_3"])
    hl(s, 39, 52, 44, C["hair_3"])
    for ex in (31, 40):
        hl(s, ex, 60, ex + 3, C["hair_0"])
        r(s, ex, 61, 4, 4, C["hair_0"])
        r(s, ex + 1, 63, 2, 2, C["teal_2"])
        px(s, ex + 1, 61, C["linen_4"])
    px(s, 30, 65, C["blush"])
    px(s, 44, 65, C["blush"])
    hl(s, 36, 67, 39, C["skin_0"])
    px(s, 35, 66, C["skin_0"])
    px(s, 40, 66, C["skin_0"])

    for i in range(9):
        px(s, 22 + i, 30 - i, C["linen_4"])
        if i < 6:
            px(s, 24 + i, 34 - i, C["sky_3"])

    s.set_clip(None)
    for cx, cy in ((2, 2), (109, 2), (2, 109), (109, 109)):
        s.set_at((cx, cy), (0, 0, 0, 0))
    return s


def draw_rug_pattern(w: int, h: int) -> pygame.Surface:
    s = surf(w, h)
    # Side cream woven fringes (left & right edges)
    for y in range(3, h - 3, 3):
        hl(s, 0, y, 2, C["linen_2"])
        px(s, 1, y, C["linen_4"])
        hl(s, w - 3, y, w - 1, C["linen_2"])
        px(s, w - 2, y, C["linen_4"])

    bx, bw = 3, w - 6
    # Outer dark slate-indigo woven border
    box_selout(s, bx, 2, bw, h - 4, C["blue_0"], C["blue_2"], C["ink"])
    r(s, bx + 2, 4, bw - 4, h - 8, C["blue_1"])
    # Warm cream & gold geometric border
    pygame.draw.rect(s, C["linen_2"], (bx + 5, 7, bw - 10, h - 14), 1)
    pygame.draw.rect(s, C["gold_1"], (bx + 7, 9, bw - 14, h - 18), 1)
    # Inner terracotta accent piping
    pygame.draw.rect(s, C["rust_1"], (bx + 9, 11, bw - 18, h - 22), 1)
    # Main field (soft dusty blue-slate with subtle alternating weave)
    fx, fy, fw, fh = bx + 11, 13, bw - 22, h - 26
    r(s, fx, fy, fw, fh, C["blue_2"])
    for y in range(fy, fy + fh):
        for x in range(fx, fx + fw):
            if (x + y) % 4 == 0:
                px(s, x, y, C["blue_3"])
            elif (x - y) % 7 == 0 and y % 2 == 0:
                px(s, x, y, C["blue_1"])

    # Delicate corner rosettes
    for cx, cy in ((fx + 4, fy + 4), (fx + fw - 7, fy + 4), (fx + 4, fy + fh - 7), (fx + fw - 7, fy + fh - 7)):
        r(s, cx, cy, 3, 3, C["linen_3"])
        px(s, cx + 1, cy + 1, C["rust_2"])

    # Stepped border diamond accents along top/bottom
    for x in range(bx + 12, bx + bw - 12, 8):
        for y in (5, h - 6):
            px(s, x, y, C["gold_2"])
            px(s, x - 1, y, C["linen_2"])
            px(s, x + 1, y, C["linen_2"])

    # Central woven diamond medallion
    mx, my = w // 2, h // 2
    for dy in range(-12, 13):
        span = 12 - abs(dy)
        if span >= 0:
            hl(s, mx - span - 4, my + dy, mx + span + 4, C["blue_1"])
    for dy in range(-9, 10):
        span = 9 - abs(dy)
        hl(s, mx - span - 2, my + dy, mx + span + 2, C["linen_2"])
    for dy in range(-6, 7):
        span = 6 - abs(dy)
        hl(s, mx - span, my + dy, mx + span, C["rust_2"])
    for dy in range(-3, 4):
        span = 3 - abs(dy)
        hl(s, mx - span, my + dy, mx + span, C["gold_2"])
    px(s, mx, my, C["linen_4"])
    return s


def draw_entrance_carpet() -> pygame.Surface:
    s = surf(64, 32)
    # Warm terracotta welcome mat with side tassels & ribbed weave (zero floating shadow!)
    for y in range(4, 28, 3):
        hl(s, 0, y, 2, C["linen_1"])
        hl(s, 61, y, 63, C["linen_1"])
    box_selout(s, 3, 2, 58, 28, C["rust_1"], C["rust_3"], C["rust_0"])
    r(s, 5, 4, 54, 24, C["rust_2"])
    pygame.draw.rect(s, C["linen_2"], (7, 6, 50, 20), 1)
    pygame.draw.rect(s, C["gold_1"], (9, 8, 46, 16), 1)
    for y in range(10, 23, 2):
        hl(s, 11, y, 52, C["rust_1"])
    for x in range(14, 51, 6):
        px(s, x, 16, C["gold_2"])
        px(s, x - 1, 15, C["linen_2"])
        px(s, x + 1, 15, C["linen_2"])
    return s


def draw_mirror() -> pygame.Surface:
    s = surf(32, 64)
    # Tall wooden mirror with decorative top arch cap
    hl(s, 7, 1, 24, C["wood_5"])
    box_selout(s, 4, 2, 24, 57, C["wood_3"], C["wood_5"], C["ink"])
    r(s, 7, 5, 18, 49, C["wood_1"])
    # Cool silver-blue glass with diagonal specular streaks & soft ambient sheen
    r(s, 8, 6, 16, 47, C["sky_0"])
    r(s, 9, 7, 14, 45, C["sky_1"])
    for y in range(7, 52):
        for x in range(9, 23):
            diag = x + y
            if diag in (26, 27, 28, 44, 45):
                px(s, x, y, C["sky_4"])
            elif diag in (29, 46):
                px(s, x, y, C["sky_2"])
            elif y > 40:
                px(s, x, y, C["blue_2"])
    # Bottom beveled ledge
    box_selout(s, 3, 56, 26, 5, C["wood_4"], C["wood_6"], C["ink"])
    hl(s, 5, 60, 26, C["wood_0"])
    return s


def draw_plant() -> pygame.Surface:
    s = surf(32, 48)
    # Terracotta pot grounded cleanly at y=44
    r(s, 8, 34, 16, 10, C["rust_2"])
    vl(s, 8, 34, 43, C["rust_3"])
    vl(s, 23, 34, 43, C["rust_0"])
    hl(s, 9, 43, 22, C["ink"])
    # Thick rolled pot rim + dark soil
    box_selout(s, 6, 30, 20, 5, C["rust_2"], C["rust_4"], C["rust_0"])
    r(s, 8, 31, 16, 2, C["wood_0"])
    px(s, 11, 31, C["wood_1"])
    px(s, 18, 32, C["wood_1"])
    # Small saucer beneath pot
    r(s, 7, 43, 18, 2, C["rust_1"])
    hl(s, 8, 44, 23, C["ink"])

    # Central woody stems
    vl(s, 16, 16, 31, C["green_0"])
    pygame.draw.line(s, C["green_0"], (16, 25), (10, 19), 1)
    pygame.draw.line(s, C["green_0"], (16, 22), (22, 17), 1)

    # Organic layered leaf clusters with hue-shifted depth & sunlit veins
    def leaf(cx: int, cy: int, rx: int, ry: int, col, hi, vein) -> None:
        pygame.draw.ellipse(s, C["sel_green"], (cx - rx - 1, cy - ry - 1, rx * 2 + 2, ry * 2 + 2))
        pygame.draw.ellipse(s, col, (cx - rx, cy - ry, rx * 2, ry * 2))
        pygame.draw.ellipse(s, hi, (cx - rx + 1, cy - ry + 1, max(2, rx + 1), max(2, ry)))
        hl(s, cx - rx + 2, cy, cx + rx - 2, vein)

    leaf(9, 25, 5, 3, C["green_1"], C["green_2"], C["green_0"])
    leaf(23, 25, 5, 3, C["green_1"], C["green_2"], C["green_0"])
    leaf(10, 18, 5, 4, C["green_2"], C["green_3"], C["green_1"])
    leaf(22, 16, 5, 4, C["green_2"], C["green_3"], C["green_1"])
    leaf(16, 21, 5, 4, C["green_1"], C["green_2"], C["green_0"])
    leaf(16, 11, 5, 5, C["green_2"], C["green_4"], C["green_1"])
    leaf(13, 13, 3, 2, C["green_3"], C["green_4"], C["green_2"])
    return s


def draw_slippers() -> pygame.Surface:
    s = surf(32, 20)
    # Left slipper slightly angled/nudged ("One slipper is turned toward the bed.")
    # Right slipper tidy & upright
    for idx, (sx, sy) in enumerate(((4, 3), (18, 2))):
        # Sole rim
        r(s, sx, sy + 1, 10, 14, C["blue_0"])
        r(s, sx + 1, sy, 8, 16, C["blue_0"])
        # Upper plush body
        r(s, sx + 1, sy + 1, 8, 13, C["blue_2"])
        r(s, sx + 2, sy + 1, 6, 5, C["blue_3"])
        hl(s, sx + 3, sy + 2, sx + 6, C["blue_4"])
        # Cozy sherpa cream cuff & inner foot opening
        r(s, sx + 1, sy + 7, 8, 3, C["linen_3"])
        hl(s, sx + 2, sy + 7, sx + 7, C["linen_4"])
        r(s, sx + 2, sy + 10, 6, 4, C["linen_1"])
        hl(s, sx + 3, sy + 11, sx + 6, C["linen_0"])
        if idx == 0:
            # Tiny nudge dot to break symmetry cleanly
            px(s, sx, sy + 12, C["blue_0"])
            px(s, sx + 9, sy + 4, C["blue_0"])
    return s


def draw_alarm_clock() -> pygame.Surface:
    s = surf(16, 16)
    # Vintage twin-bell bedside clock (resting flat on nightstand doily)
    for bx in (2, 10):
        r(s, bx, 2, 4, 3, C["gold_2"])
        hl(s, bx + 1, 1, bx + 2, C["gold_3"])
        px(s, bx, 4, C["gold_0"])
    # Little brass bell hammer
    px(s, 7, 2, C["gold_1"])
    px(s, 8, 2, C["gold_1"])
    vl(s, 7, 3, 4, C["wood_0"])
    # Body
    box_selout(s, 2, 4, 12, 10, C["rust_2"], C["rust_4"], C["ink"])
    r(s, 4, 6, 8, 6, C["linen_4"])
    r(s, 4, 6, 8, 1, C["linen_1"])
    # Crisp 7:14 clock hands
    vl(s, 7, 7, 9, C["ink"])
    hl(s, 7, 9, 10, C["ink"])
    px(s, 6, 10, C["rust_0"])
    # Feet
    px(s, 3, 14, C["gold_0"])
    px(s, 12, 14, C["gold_0"])
    return s


def draw_open_notebook() -> pygame.Surface:
    s = surf(32, 24)
    # Compact hardcover journal centered cleanly inside 32x24 so it sits neatly on the desk
    box_selout(s, 6, 6, 22, 13, C["rust_1"], C["rust_3"], C["ink"])
    r(s, 8, 7, 8, 10, C["linen_3"])
    r(s, 17, 7, 9, 10, C["linen_4"])
    hl(s, 8, 7, 15, C["linen_4"])
    hl(s, 18, 7, 25, C["linen_4"])
    hl(s, 8, 16, 25, C["linen_0"])
    vl(s, 16, 7, 17, C["linen_0"])
    hl(s, 9, 9, 14, C["rust_2"])
    for ly in (11, 13, 15):
        hl(s, 9, ly, 14 if ly != 15 else 12, C["blue_2"])
    hl(s, 19, 14, 23, C["blue_2"])
    # Short ribbon bookmark tucked at bottom edge (doesn't hang onto player below)
    vl(s, 16, 17, 19, C["rust_2"])
    px(s, 16, 20, C["rust_0"])
    # Tiny resting pencil on right page
    for i in range(5):
        px(s, 22 + i // 2, 8 + i, C["gold_2"])
    px(s, 24, 13, C["ink"])
    return s


def draw_lamp() -> pygame.Surface:
    s = surf(16, 24)
    # Warm fabric shade (soft cozy glow)
    hl(s, 4, 3, 11, C["gold_3"])
    r(s, 3, 4, 10, 2, C["lamp_glow"])
    r(s, 2, 6, 12, 6, C["gold_2"])
    r(s, 3, 6, 8, 5, C["lamp_glow"])
    r(s, 4, 7, 5, 3, C["linen_4"])
    hl(s, 2, 11, 13, C["gold_1"])
    hl(s, 3, 12, 12, C["gold_0"])
    # Finial cap
    px(s, 7, 2, C["gold_2"])
    px(s, 8, 2, C["gold_1"])
    # Brass neck & weighted base
    vl(s, 7, 13, 18, C["gold_2"])
    vl(s, 8, 13, 18, C["gold_0"])
    box_selout(s, 4, 18, 8, 4, C["wood_3"], C["wood_5"], C["ink"])
    hl(s, 5, 21, 10, C["gold_0"])
    return s


def draw_door() -> pygame.Surface:
    s = surf(48, 80)
    box_selout(s, 4, 2, 40, 76, C["wood_4"], C["wood_6"], C["ink"])
    r(s, 8, 6, 32, 70, C["wood_2"])
    for py0, ph in ((10, 28), (43, 27)):
        r(s, 12, py0, 24, ph, C["wood_1"])
        r(s, 14, py0 + 2, 20, ph - 4, C["wood_3"])
        hl(s, 14, py0 + 2, 33, C["wood_5"])
    r(s, 34, 39, 4, 3, C["gold_2"])
    px(s, 35, 39, C["gold_3"])
    px(s, 36, 44, C["ink"])
    return s


# ---------------------------------------------------------------------------
# 3. Protagonist Sprite Sheet (4x4 of 32x40 logical -> 64x80, 256x320)
#    Canonical identity: teenage boy with messy espresso-brown hair,
#    teal zip-up hoodie over cream tee, drawstrings, dark charcoal trousers,
#    and chestnut sneakers. Matches his younger child self in the photo frame.
# ---------------------------------------------------------------------------
def draw_protagonist_frame(direction: str, step: int) -> pygame.Surface:
    f = surf(32, 40)
    bob = 1 if step in (1, 3) else 0
    arm_swing = (0, 2, -1, -2)[step]
    head_y = 1 + bob

    # Slim teenage trousers & sneakers — grounded anchor ALWAYS ends at y=38 (2x bottom=78!)
    if direction in ("down", "up"):
        poses = (
            (10, 36, 17, 36),
            (10, 34, 17, 36),
            (10, 36, 17, 36),
            (10, 36, 17, 34),
        )
        lx, lfy, rx, rfy = poses[step]
        for idx, (x, fy) in enumerate(((lx, lfy), (rx, rfy))):
            pant = C["pant_1"] if idx == 0 else C["pant_2"]
            r(f, x, fy - 8, 6, 8, C["pant_0"])
            r(f, x + 1, fy - 7, 4, 7, pant)
            vl(f, x + 1, fy - 6, fy - 2, C["pant_2"])
            r(f, x - 1, fy, 7, 2, C["shoe_0"])
            r(f, x, fy + 2, 5, 1, C["linen_2"])
            r(f, x, fy, 5, 2, C["shoe_1"])
            hl(f, x + 1, fy, x + 3, C["shoe_2"])
    else:
        facing = -1 if direction == "left" else 1
        stride = (0, 3, -1, -3)[step]
        far_x = 13 - stride
        near_x = 13 + stride
        for is_near, x in ((False, far_x), (True, near_x)):
            fy = 36
            pant = C["pant_1"] if not is_near else C["pant_2"]
            r(f, x, fy - 8, 6, 8, C["pant_0"])
            r(f, x + 1, fy - 7, 4, 7, pant)
            toe = x - 1 if facing == -1 else x + 1
            r(f, toe, fy, 6, 2, C["shoe_0"])
            r(f, toe + 1, fy + 2, 4, 1, C["linen_2"])
            r(f, toe + 1, fy, 4, 2, C["shoe_1"])
            hl(f, toe + (1 if facing == -1 else 2), fy, toe + (2 if facing == -1 else 3), C["shoe_2"])

    ty = 17 + bob
    # Hoodie sleeves & hands
    if direction in ("down", "up"):
        for side, base_x in ((-1, 4), (1, 23)):
            ay = ty + 2 + (arm_swing if side == -1 else -arm_swing) // 2
            r(f, base_x, ay + 1, 5, 8, C["teal_0"])
            r(f, base_x + 1, ay, 3, 2, C["teal_0"])
            r(f, base_x + 1, ay + 1, 3, 6, C["teal_2"] if direction == "down" else C["teal_1"])
            vl(f, base_x + 1, ay + 1, ay + 5, C["teal_3"] if side == -1 else C["teal_2"])
            r(f, base_x + 1, ay + 7, 3, 2, C["skin_1"])
            px(f, base_x + 2, ay + 7, C["skin_2"])
    else:
        far_ax = 12 - arm_swing
        r(f, far_ax, ty + 3, 4, 8, C["teal_0"])
        r(f, far_ax + 1, ty + 4, 2, 5, C["teal_1"])
        r(f, far_ax + 1, ty + 9, 2, 2, C["skin_0"])

    # Teenage boy torso: slightly broader shoulders, teal zip-up hoodie over cream tee
    if direction in ("down", "up"):
        r(f, 8, ty, 16, 13, C["hair_0"])
        r(f, 7, ty + 2, 18, 10, C["hair_0"])
        r(f, 8, ty + 1, 16, 11, C["teal_1"])
        r(f, 8, ty + 1, 7, 10, C["teal_2"])
        vl(f, 8, ty + 2, ty + 9, C["teal_3"])
        hl(f, 9, ty + 1, 22, C["teal_3"])
        hl(f, 8, ty + 11, 23, C["teal_0"])
        if direction == "down":
            r(f, 13, ty + 1, 6, 10, C["linen_3"])
            hl(f, 13, ty + 1, 18, C["linen_4"])
            vl(f, 12, ty + 1, ty + 10, C["teal_0"])
            vl(f, 19, ty + 1, ty + 10, C["teal_0"])
            vl(f, 13, ty + 2, ty + 6, C["linen_2"])
            vl(f, 18, ty + 2, ty + 6, C["linen_2"])
            hl(f, 8, ty + 10, 12, C["teal_0"])
            hl(f, 19, ty + 10, 23, C["teal_0"])
        else:
            r(f, 10, ty + 1, 12, 4, C["teal_0"])
            r(f, 11, ty + 1, 10, 3, C["teal_2"])
            hl(f, 11, ty + 1, 20, C["teal_3"])
            hl(f, 10, ty + 5, 21, C["teal_0"])
            vl(f, 16, ty + 5, ty + 10, C["teal_0"])
    else:
        r(f, 11, ty, 10, 13, C["hair_0"])
        r(f, 10, ty + 2, 12, 10, C["hair_0"])
        r(f, 11, ty + 1, 10, 11, C["teal_1"])
        r(f, 11, ty + 1, 5, 10, C["teal_2"])
        hl(f, 11, ty + 1, 20, C["teal_3"])
        if direction == "left":
            r(f, 11, ty + 1, 3, 4, C["linen_3"])
            r(f, 18, ty + 1, 4, 3, C["teal_0"])
            r(f, 18, ty + 1, 3, 2, C["teal_2"])
        else:
            r(f, 18, ty + 1, 3, 4, C["linen_3"])
            r(f, 10, ty + 1, 4, 3, C["teal_0"])
            r(f, 11, ty + 1, 3, 2, C["teal_2"])
        near_ax = 13 + arm_swing
        r(f, near_ax, ty + 3, 5, 8, C["teal_0"])
        r(f, near_ax + 1, ty + 2, 3, 2, C["teal_0"])
        r(f, near_ax + 1, ty + 3, 3, 5, C["teal_2"])
        vl(f, near_ax + 1, ty + 3, ty + 7, C["teal_3"])
        r(f, near_ax + 1, ty + 8, 3, 2, C["skin_2"])

    # Teenage boy head & messy short layered espresso-brown hair (no bob, no hairpin!)
    def boy_hair_cap(hx: int, hy: int, hw: int, hh: int) -> None:
        r(f, hx + 2, hy, hw - 4, hh, C["hair_0"])
        r(f, hx + 1, hy + 1, hw - 2, hh - 2, C["hair_0"])
        r(f, hx, hy + 3, hw, hh - 5, C["hair_0"])
        r(f, hx + 2, hy + 1, hw - 4, hh - 2, C["hair_1"])
        r(f, hx + 1, hy + 3, hw - 2, hh - 5, C["hair_1"])

    if direction == "down":
        boy_hair_cap(7, head_y + 1, 18, 16)
        px(f, 11, head_y, C["hair_0"])
        r(f, 12, head_y, 3, 2, C["hair_2"])
        px(f, 17, head_y, C["hair_0"])
        px(f, 6, head_y + 6, C["hair_0"])
        px(f, 25, head_y + 5, C["hair_0"])
        r(f, 9, head_y + 8, 14, 6, C["skin_2"])
        r(f, 10, head_y + 14, 12, 2, C["skin_2"])
        hl(f, 11, head_y + 16, 20, C["skin_1"])
        hl(f, 10, head_y + 8, 21, C["skin_1"])
        px(f, 8, head_y + 11, C["skin_1"])
        px(f, 23, head_y + 11, C["skin_1"])
        r(f, 9, head_y + 2, 14, 5, C["hair_2"])
        r(f, 8, head_y + 4, 16, 4, C["hair_2"])
        r(f, 8, head_y + 7, 3, 3, C["hair_2"])
        r(f, 13, head_y + 6, 3, 4, C["hair_2"])
        r(f, 18, head_y + 6, 3, 3, C["hair_2"])
        r(f, 21, head_y + 7, 3, 3, C["hair_2"])
        hl(f, 10, head_y + 3, 14, C["hair_3"])
        hl(f, 17, head_y + 3, 21, C["hair_3"])
        for ex in (11, 18):
            hl(f, ex, head_y + 10, ex + 2, C["hair_0"])
            r(f, ex, head_y + 11, 3, 3, C["hair_0"])
            px(f, ex + 1, head_y + 13, C["teal_1"])
            px(f, ex, head_y + 11, C["linen_4"])
        hl(f, 15, head_y + 15, 16, C["skin_0"])
    elif direction == "up":
        boy_hair_cap(7, head_y + 1, 18, 16)
        px(f, 11, head_y, C["hair_0"])
        r(f, 12, head_y, 3, 2, C["hair_2"])
        px(f, 6, head_y + 6, C["hair_0"])
        px(f, 25, head_y + 5, C["hair_0"])
        r(f, 9, head_y + 2, 14, 10, C["hair_2"])
        r(f, 8, head_y + 4, 16, 7, C["hair_2"])
        hl(f, 10, head_y + 4, 14, C["hair_3"])
        hl(f, 17, head_y + 4, 21, C["hair_3"])
        r(f, 12, head_y + 15, 8, 2, C["skin_1"])
        px(f, 9, head_y + 14, C["hair_0"])
        px(f, 22, head_y + 14, C["hair_0"])
    else:
        left = direction == "left"
        boy_hair_cap(8 if left else 6, head_y + 1, 18, 16)
        px(f, 13 if left else 17, head_y, C["hair_0"])
        r(f, 14, head_y, 3, 2, C["hair_2"])
        px(f, 25 if left else 6, head_y + 9, C["hair_0"])
        fx = 8 if left else 12
        r(f, fx, head_y + 8, 11, 6, C["skin_2"])
        r(f, fx + (1 if left else 0), head_y + 14, 9, 2, C["skin_2"])
        hl(f, fx + (2 if left else 1), head_y + 16, fx + (8 if left else 7), C["skin_1"])
        px(f, fx + (10 if left else 0), head_y + 11, C["skin_1"])
        r(f, 9 if left else 8, head_y + 2, 14, 5, C["hair_2"])
        hl(f, 11 if left else 10, head_y + 3, 18 if left else 17, C["hair_3"])
        ex = fx + (2 if left else 6)
        hl(f, ex, head_y + 10, ex + 2, C["hair_0"])
        r(f, ex, head_y + 11, 3, 3, C["hair_0"])
        px(f, ex + 1, head_y + 13, C["teal_1"])
        px(f, ex, head_y + 11, C["linen_4"])

    return f


def build_protagonist_sheet() -> None:
    sheet = surf(64 * 4, 80 * 4)
    directions = ("down", "left", "right", "up")
    for row, direction in enumerate(directions):
        sigs = set()
        for col in range(4):
            small = draw_protagonist_frame(direction, col)
            frame = pygame.transform.scale(small, (64, 80))
            check_crisp_alpha(frame, f"protagonist_{direction}_{col}")
            bottom = frame.get_bounding_rect().bottom
            if bottom != 78:
                raise AssertionError(
                    f"Protagonist {direction}[{col}] bottom={bottom}, expected 78"
                )
            sig = pygame.image.tobytes(frame, "RGBA")
            sigs.add(sig)
            sheet.blit(frame, (col * 64, row * 80))
        if len(sigs) < 3:
            raise AssertionError(f"Direction {direction} frames lack distinct walk poses")
    pygame.image.save(sheet, str(CANDIDATES / "protagonist_walk_candidate.png"))


def main() -> None:
    pygame.init()
    build_floorboards()
    build_wall_fill()
    build_bedroom_tiles()

    sprite_builders = {
        "bed.png": draw_bed,
        "desk.png": draw_desk,
        "bookshelf.png": draw_bookshelf,
        "nightstand.png": draw_nightstand,
        "chair.png": draw_chair,
        "wardrobe.png": draw_wardrobe,
        "window.png": draw_window,
        "picture_frame.png": draw_picture_frame,
        "rug.png": lambda: draw_rug_pattern(128, 96),
        "mirror.png": draw_mirror,
        "plant.png": draw_plant,
        "slippers.png": draw_slippers,
        "alarm_clock.png": draw_alarm_clock,
        "open_notebook.png": draw_open_notebook,
        "lamp.png": draw_lamp,
        "door.png": draw_door,
    }
    for filename, builder in sprite_builders.items():
        logical = builder()
        check_crisp_alpha(logical, filename)
        save_2x(logical, SPRITES / filename)

    v3_rug = draw_rug_pattern(112, 84)
    check_crisp_alpha(v3_rug, "bedroom_candidate_v3_rug.png")
    save_2x(v3_rug, CANDIDATES / "bedroom_candidate_v3_rug.png")

    entry = draw_entrance_carpet()
    check_crisp_alpha(entry, "bedroom_candidate_entrance_carpet.png")
    save_2x(entry, CANDIDATES / "bedroom_candidate_entrance_carpet.png")

    picture_zoom = draw_picture_frame_zoom()
    check_crisp_alpha(picture_zoom, "picture_frame_zoom.png")
    save_2x(picture_zoom, SPRITES / "picture_frame_zoom.png")

    build_protagonist_sheet()
    pygame.quit()
    print("Upgraded all bedroom pixel art assets cleanly on 2x GBA logical grid.")


if __name__ == "__main__":
    main()
