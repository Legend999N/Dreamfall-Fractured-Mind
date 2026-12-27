"""Build DreamFall V5 Reality Bedroom candidate (Concept A — Warm Zoned Loft).

Creates candidate-only files (leaving V3, V4, maps/bedroom.py, and active sprites untouched):
- assets/bedroom/candidates/bedroom_candidate_v5_*.png + .tsx floorboards tileset
- maps/bedroom_candidate_v5.tmx (40x23, 32x32 grid, same layers/spawn as V3)

Preserves:
- Approved teenage boy protagonist (protagonist_walk_candidate.png)
- Existing photograph artwork & popup illustration (picture_frame.png + picture_frame_zoom.png)
- Smaller V4 slippers (bedroom_candidate_v4_slippers.png) and corkboard (bedroom_candidate_v4_corkboard.png)
- All 14 established interactions (no invented dialogue/canon on new decorative props)
"""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parents[1]
V3_TMX = ROOT / "maps" / "bedroom_candidate_v3.tmx"
V5_TMX = ROOT / "maps" / "bedroom_candidate_v5.tmx"
CANDS = ROOT / "assets" / "bedroom" / "candidates"
V5_FLOOR_TSX = CANDS / "bedroom_candidate_v5_floorboards.tsx"

C = {
    "ink": (43, 29, 32, 255),
    "wood_0": (59, 37, 29, 255),
    "wood_1": (88, 55, 37, 255),
    "wood_2": (122, 77, 48, 255),
    "wood_3": (156, 102, 62, 255),
    "wood_4": (188, 130, 80, 255),
    "wood_5": (214, 160, 102, 255),
    "wood_6": (235, 192, 134, 255),
    "linen_0": (162, 146, 128, 255),
    "linen_1": (199, 184, 163, 255),
    "linen_2": (226, 215, 196, 255),
    "linen_3": (244, 237, 222, 255),
    "linen_4": (253, 249, 238, 255),
    "blue_0": (44, 56, 74, 255),
    "blue_1": (62, 82, 106, 255),
    "blue_2": (86, 114, 138, 255),
    "blue_3": (120, 150, 171, 255),
    "blue_4": (165, 190, 204, 255),
    "rust_0": (104, 47, 41, 255),
    "rust_1": (146, 68, 52, 255),
    "rust_2": (184, 96, 69, 255),
    "rust_3": (214, 132, 95, 255),
    "rust_4": (235, 170, 129, 255),
    "curt_2": (184, 148, 128, 255),
    "curt_3": (214, 184, 160, 255),
    "gold_0": (135, 92, 40, 255),
    "gold_1": (188, 138, 63, 255),
    "gold_2": (229, 184, 99, 255),
    "gold_3": (250, 224, 150, 255),
    "green_0": (45, 66, 52, 255),
    "green_1": (70, 104, 71, 255),
    "green_2": (110, 146, 86, 255),
    "green_3": (158, 185, 106, 255),
    "green_4": (204, 217, 142, 255),
    "sage_1": (86, 116, 104, 255),
    "sage_2": (126, 158, 140, 255),
    "plum_1": (114, 62, 82, 255),
    "plum_2": (152, 88, 106, 255),
}


def surf(w: int, h: int) -> pygame.Surface:
    return pygame.Surface((w, h), pygame.SRCALPHA)


def r(s, x, y, w, h, c):
    pygame.draw.rect(s, c, (x, y, w, h))


def hl(s, x0, y, x1, c):
    pygame.draw.line(s, c, (x0, y), (x1, y), 1)


def vl(s, x, y0, y1, c):
    pygame.draw.line(s, c, (x, y0), (x, y1), 1)


def px(s, x, y, c):
    if 0 <= x < s.get_width() and 0 <= y < s.get_height():
        s.set_at((x, y), c)


def box_selout(s, x, y, w, h, fill, lit, dark):
    r(s, x, y, w, h, fill)
    hl(s, x, y, x + w - 1, lit)
    vl(s, x, y, y + h - 1, lit)
    hl(s, x + 1, y + h - 1, x + w - 1, dark)
    vl(s, x + w - 1, y + 1, y + h - 1, dark)
    px(s, x + w - 1, y + h - 1, C["ink"])


def save_2x(logical: pygame.Surface, name: str) -> tuple[str, tuple[int, int], pygame.Rect]:
    path = CANDS / name
    out = pygame.transform.scale(logical, (logical.get_width() * 2, logical.get_height() * 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    pygame.image.save(out, str(path))
    return f"../assets/bedroom/candidates/{name}", out.get_size(), out.get_bounding_rect()


def build_floorboards() -> None:
    """16x16 logical -> 32x32 tileset (16 tiles): soft warm-honey horizontal planks."""
    atlas = surf(16 * 16, 16)
    tones = (
        (178, 126, 78, 255), (186, 134, 84, 255),
        (172, 120, 74, 255), (192, 140, 90, 255),
    )
    seam = (134, 90, 52, 255)
    hi = (206, 154, 100, 255)
    grain_specs = (
        ((2, 4, 6), (9, 10, 12)),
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
        hl(atlas, x0, 0, x0 + 15, hi)
        hl(atlas, x0, 14, x0 + 15, (154, 106, 64, 255))
        hl(atlas, x0, 15, x0 + 15, seam)
        for gx, gy, gw in grain_specs[tid % 4]:
            hl(atlas, x0 + gx, gy, min(x0 + 15, x0 + gx + gw - 1), seam if tid % 2 else (164, 114, 70, 255))
        if has_grain:
            kx = x0 + (4 + (tid * 3) % 8)
            ky = 7 + (tid % 3)
            px(atlas, kx, ky, (132, 86, 50, 255))
            px(atlas, kx + 1, ky, (132, 86, 50, 255))
        if has_joint:
            vl(atlas, x0, 1, 14, seam)
            vl(atlas, x0 + 1, 2, 13, hi)
            px(atlas, x0 + 2, 3, C["wood_1"])
            px(atlas, x0 + 2, 12, C["wood_1"])
    save_2x(atlas, "bedroom_candidate_v5_floorboards.png")

    tsx = """<?xml version="1.0" encoding="UTF-8"?>
<tileset version="1.10" tiledversion="1.12.2" name="DreamfallBedroomV5Floorboards" tilewidth="32" tileheight="32" tilecount="16" columns="16">
 <image source="bedroom_candidate_v5_floorboards.png" width="512" height="32"/>
</tileset>
"""
    V5_FLOOR_TSX.write_text(tsx, encoding="utf-8")


def build_wall_ao():
    """640x368 logical -> 1280x736 perimeter ambient occlusion shading on floor edges."""
    s = surf(640, 368)
    for i in range(7):
        hl(s, 16, 80 + i, 623, (46, 30, 24, max(0, 48 - i * 7)))
    for i in range(4):
        alpha = 34 - i * 8
        vl(s, 16 + i, 80, 351, (46, 30, 24, alpha))
        vl(s, 623 - i, 80, 351, (46, 30, 24, alpha))
        hl(s, 16, 351 - i, 623, (46, 30, 24, alpha // 2))
    return save_2x(s, "bedroom_candidate_v5_wall_ao.png")


def build_zone_rug(w_log: int, h_log: int, palette: str, filename: str):
    s = surf(w_log, h_log)
    if palette == "slate":
        outer, mid, field, weave, trim, accent = (
            C["blue_0"], C["blue_1"], C["blue_2"], C["blue_3"], C["linen_2"], C["rust_2"]
        )
    elif palette == "terracotta":
        outer, mid, field, weave, trim, accent = (
            C["rust_0"], C["rust_1"], C["curt_2"], C["curt_3"], C["linen_3"], C["gold_2"]
        )
    else:
        outer, mid, field, weave, trim, accent = (
            C["green_0"], C["sage_1"], C["sage_2"], C["linen_2"], C["linen_3"], C["gold_2"]
        )
    for y in range(4, h_log - 4, 3):
        hl(s, 0, y, 2, C["linen_1"])
        px(s, 1, y, C["linen_4"])
        hl(s, w_log - 3, y, w_log - 1, C["linen_1"])
        px(s, w_log - 2, y, C["linen_4"])
    box_selout(s, 3, 2, w_log - 6, h_log - 4, outer, weave, C["ink"])
    r(s, 5, 4, w_log - 10, h_log - 8, mid)
    pygame.draw.rect(s, trim, (7, 6, w_log - 14, h_log - 12), 1)
    pygame.draw.rect(s, accent, (9, 8, w_log - 18, h_log - 16), 1)
    fx, fy, fw, fh = 11, 10, w_log - 22, h_log - 20
    r(s, fx, fy, fw, fh, field)
    for y in range(fy, fy + fh):
        for x in range(fx, fx + fw):
            if (x + y) % 4 == 0:
                px(s, x, y, weave if palette != "sage" else C["sage_1"])
            elif (x - y) % 9 == 0 and y % 2 == 0:
                px(s, x, y, mid)
    mx, my = w_log // 2, h_log // 2
    for dy in range(-7, 8):
        span = 7 - abs(dy)
        hl(s, mx - span, my + dy, mx + span, trim)
    for dy in range(-4, 5):
        span = 4 - abs(dy)
        hl(s, mx - span, my + dy, mx + span, accent)
    return save_2x(s, filename)


def build_sunlight():
    s = surf(160, 128)
    for p in range(2):
        for row_y, rh in ((2, 44), (50, 44)):
            px0 = 6 + p * 30
            for dy in range(rh):
                y = row_y + dy
                if y >= 128:
                    continue
                sx = px0 + int(y * 0.44)
                r(s, sx - 1, y, 24, 1, (255, 244, 206, 24))
                fade = 1.0 if y < 74 else max(0.0, 1.0 - (y - 74) / 46.0)
                if fade > 0.2:
                    r(s, sx + 1, y, 20, 1, (255, 248, 218, int(50 * fade)))
    return save_2x(s, "bedroom_candidate_v5_sunlight.png")


def build_lamp_glow(rad: int, filename: str):
    g = surf(rad * 2, rad * 2)
    pygame.draw.circle(g, (255, 224, 148, 20), (rad, rad), rad)
    pygame.draw.circle(g, (255, 232, 168, 24), (rad, rad), int(rad * 0.65))
    pygame.draw.circle(g, (255, 242, 198, 22), (rad, rad), int(rad * 0.34))
    path = CANDS / filename
    pygame.image.save(g, str(path))
    return f"../assets/bedroom/candidates/{filename}", g.get_size(), g.get_bounding_rect()


def build_armchair():
    s = surf(38, 40)
    box_selout(s, 5, 3, 28, 17, C["rust_2"], C["rust_4"], C["rust_0"])
    r(s, 7, 5, 24, 12, C["rust_3"])
    hl(s, 8, 5, 29, C["rust_4"])
    px(s, 13, 10, C["rust_1"])
    px(s, 24, 10, C["rust_1"])
    px(s, 18, 12, C["rust_1"])
    box_selout(s, 2, 14, 7, 17, C["rust_2"], C["rust_4"], C["rust_0"])
    box_selout(s, 29, 14, 7, 17, C["rust_1"], C["rust_3"], C["ink"])
    box_selout(s, 7, 18, 24, 12, C["rust_3"], C["rust_4"], C["rust_0"])
    r(s, 9, 19, 20, 7, C["rust_2"])
    hl(s, 10, 19, 27, C["rust_4"])
    box_selout(s, 9, 12, 9, 8, C["linen_3"], C["linen_4"], C["linen_1"])
    hl(s, 10, 15, 16, C["linen_2"])
    box_selout(s, 5, 29, 28, 5, C["wood_2"], C["wood_4"], C["ink"])
    for lx in (6, 28):
        r(s, lx, 34, 4, 4, C["wood_1"])
        hl(s, lx, 37, lx + 3, C["ink"])
    return save_2x(s, "bedroom_candidate_v5_armchair.png")


def build_floor_lamp():
    s = surf(22, 52)
    for y in range(3, 15):
        grow = (y - 3) // 4
        x0 = 5 - grow
        w = 12 + grow * 2
        r(s, x0, y, w, 1, C["linen_3"])
        vl(s, x0, y, y, C["linen_4"])
        vl(s, x0 + w - 1, y, y, C["linen_1"])
        if y >= 5:
            for px_ in range(x0 + 3, x0 + w - 2, 3):
                px(s, px_, y, C["linen_2"])
    hl(s, 5, 3, 16, C["gold_2"])
    hl(s, 2, 14, 19, C["gold_1"])
    hl(s, 5, 15, 16, C["gold_3"])
    r(s, 10, 15, 2, 30, C["wood_2"])
    vl(s, 10, 15, 44, C["wood_5"])
    r(s, 9, 26, 4, 2, C["gold_1"])
    r(s, 6, 44, 10, 4, C["wood_1"])
    r(s, 7, 43, 8, 2, C["wood_4"])
    hl(s, 6, 47, 15, C["ink"])
    return save_2x(s, "bedroom_candidate_v5_floor_lamp.png")


def build_tea_table():
    s = surf(30, 26)
    box_selout(s, 3, 5, 24, 12, C["wood_4"], C["wood_6"], C["wood_1"])
    r(s, 5, 7, 20, 8, C["wood_5"])
    hl(s, 5, 7, 24, C["wood_6"])
    r(s, 7, 8, 6, 5, C["linen_1"])
    box_selout(s, 8, 7, 5, 5, C["linen_3"], C["linen_4"], C["linen_1"])
    px(s, 10, 8, C["wood_2"])
    px(s, 13, 9, C["linen_2"])
    box_selout(s, 16, 8, 8, 6, C["blue_2"], C["blue_4"], C["blue_0"])
    hl(s, 17, 11, 22, C["linen_3"])
    r(s, 5, 17, 20, 3, C["wood_2"])
    for lx in (6, 20):
        r(s, lx, 20, 4, 5, C["wood_1"])
        vl(s, lx, 20, 24, C["wood_3"])
        hl(s, lx, 24, lx + 3, C["ink"])
    return save_2x(s, "bedroom_candidate_v5_tea_table.png")


def build_wall_shelf():
    s = surf(42, 22)
    box_selout(s, 3, 13, 36, 4, C["wood_3"], C["wood_6"], C["wood_0"])
    for bx in (8, 30):
        r(s, bx, 17, 4, 3, C["wood_1"])
        px(s, bx, 19, C["ink"])
    box_selout(s, 6, 8, 7, 5, C["rust_2"], C["rust_3"], C["rust_0"])
    r(s, 7, 5, 5, 3, C["green_2"])
    px(s, 9, 3, C["green_3"])
    px(s, 8, 4, C["green_4"])
    for bx, bw, bh, c0, c1 in (
        (17, 3, 9, C["blue_2"], C["blue_3"]),
        (20, 3, 10, C["rust_2"], C["rust_3"]),
        (23, 3, 8, C["gold_1"], C["gold_2"]),
        (27, 4, 7, C["sage_1"], C["sage_2"]),
    ):
        r(s, bx, 13 - bh, bw, bh, c0)
        vl(s, bx, 13 - bh, 12, c1)
        hl(s, bx, 15 - bh, bx + bw - 1, C["linen_3"])
    box_selout(s, 32, 9, 5, 4, C["linen_3"], C["linen_4"], C["linen_0"])
    return save_2x(s, "bedroom_candidate_v5_wall_shelf.png")


def build_floor_books():
    s = surf(22, 20)
    box_selout(s, 3, 10, 14, 7, C["plum_1"], C["plum_2"], C["ink"])
    hl(s, 4, 15, 15, C["linen_2"])
    box_selout(s, 5, 6, 13, 6, C["blue_1"], C["blue_3"], C["blue_0"])
    hl(s, 6, 10, 16, C["linen_3"])
    box_selout(s, 7, 3, 9, 4, C["gold_1"], C["gold_3"], C["gold_0"])
    return save_2x(s, "bedroom_candidate_v5_floor_books.png")


def build_small_stool():
    s = surf(20, 20)
    pygame.draw.ellipse(s, C["wood_1"], (3, 4, 14, 9))
    pygame.draw.ellipse(s, C["wood_4"], (3, 3, 14, 8))
    pygame.draw.ellipse(s, C["wood_5"], (5, 4, 10, 5))
    r(s, 4, 11, 3, 6, C["wood_1"])
    r(s, 13, 11, 3, 6, C["wood_1"])
    r(s, 8, 12, 4, 5, C["wood_0"])
    hl(s, 4, 16, 6, C["ink"])
    hl(s, 13, 16, 15, C["ink"])
    return save_2x(s, "bedroom_candidate_v5_small_stool.png")


def build_trailing_vine():
    s = surf(22, 30)
    px(s, 10, 2, C["wood_1"])
    vl(s, 8, 3, 6, C["linen_0"])
    vl(s, 13, 3, 6, C["linen_0"])
    box_selout(s, 6, 6, 10, 7, C["rust_2"], C["rust_3"], C["rust_0"])
    for cx, cy, cw, ch, col in (
        (5, 10, 6, 4, C["green_1"]), (11, 10, 6, 4, C["green_2"]),
        (4, 14, 4, 5, C["green_2"]), (8, 13, 6, 5, C["green_3"]),
        (14, 14, 4, 6, C["green_1"]), (6, 19, 3, 5, C["green_1"]),
        (10, 18, 4, 6, C["green_2"]), (15, 20, 3, 5, C["green_2"]),
        (9, 24, 3, 3, C["green_3"]),
    ):
        r(s, cx, cy, cw, ch, col)
        px(s, cx, cy, C["green_4"] if col == C["green_3"] else C["green_2"])
    return save_2x(s, "bedroom_candidate_v5_trailing_vine.png")


def set_prop(obj: ET.Element, x: int, y: int, width: int | None = None, height: int | None = None,
             asset: str | None = None, depth_sort_y: int | None = None) -> None:
    obj.set("x", str(x))
    obj.set("y", str(y))
    if width is not None:
        obj.set("width", str(width))
    if height is not None:
        obj.set("height", str(height))
    h = int(obj.get("height"))
    props = obj.find("properties")
    if props is not None:
        for p in props.findall("property"):
            name = p.get("name")
            if name == "asset" and asset is not None:
                p.set("value", asset)
            elif name == "depth_sort_y":
                p.set("value", str(depth_sort_y if depth_sort_y is not None else y + h))
    img = obj.find("image")
    if img is not None:
        if asset is not None:
            img.set("source", asset)
        if width is not None:
            img.set("width", str(width))
        if height is not None:
            img.set("height", str(height))


def make_img_obj(obj_id: int, name: str, kind: str, x: int, y: int, w: int, h: int,
                 asset: str, render_layer: str, depth_sort_y: int | None = None) -> ET.Element:
    obj = ET.Element("object", {
        "id": str(obj_id),
        "name": name,
        "x": str(x),
        "y": str(y),
        "width": str(w),
        "height": str(h),
    })
    props = ET.SubElement(obj, "properties")
    ET.SubElement(props, "property", {"name": "asset", "value": asset})
    ET.SubElement(props, "property", {"name": "kind", "value": kind})
    ET.SubElement(props, "property", {"name": "render_layer", "value": render_layer})
    if depth_sort_y is not None:
        ET.SubElement(props, "property", {"name": "depth_sort_y", "type": "int", "value": str(depth_sort_y)})
    ET.SubElement(obj, "image", {"source": asset, "width": str(w), "height": str(h)})
    return obj


def set_rect(obj: ET.Element, x: int, y: int, w: int, h: int) -> None:
    obj.set("x", str(x))
    obj.set("y", str(y))
    obj.set("width", str(w))
    obj.set("height", str(h))


def add_rect(parent: ET.Element, obj_id: int, name: str, x: int, y: int, w: int, h: int) -> None:
    ET.SubElement(parent, "object", {
        "id": str(obj_id),
        "name": name,
        "x": str(x),
        "y": str(y),
        "width": str(w),
        "height": str(h),
    })


def build_v5_map(meta: dict[str, tuple[str, tuple[int, int], pygame.Rect]]) -> None:
    tree = ET.parse(V3_TMX)
    root = tree.getroot()
    root.set("nextobjectid", "230")

    map_props = root.find("properties")
    if map_props is not None:
        for p in map_props.findall("property"):
            if p.get("name") == "candidate_generator_version":
                p.set("value", "7")
            elif p.get("name") == "visual_direction":
                p.set("value", "V5 candidate (Concept A — Warm Zoned Loft)")

    # Swap floorboards tileset to softer honey staggered planks
    for ts in root.findall("tileset"):
        if "floorboards.tsx" in ts.get("source", ""):
            ts.set("source", "../assets/bedroom/candidates/bedroom_candidate_v5_floorboards.tsx")

    prop_group = root.find("objectgroup[@name='Bedroom Props']")
    coll_group = root.find("objectgroup[@name='Furniture Collision']")
    if prop_group is None or coll_group is None:
        raise ValueError("V3 map is missing required object groups")

    orig_props = {o.get("name"): o for o in prop_group.findall("object")}
    colls = {o.get("name"): o for o in coll_group.findall("object")}

    # --- Reposition core V3 props into Concept A's 4 lived-in zones ---
    # Top-left dressing corner (mirror past x=280 so ZERO top-left HUD overlap!)
    # Top-center/right sleep & memory sanctuary (photo clearly right of bed!)
    # Top-right reading bookshelf corner
    # Lower-left study desk nook (zero bottom HUD overlap!)
    # Bottom-center entryway framed by plant + stool
    set_prop(orig_props["rug"], 620, 174, *meta["sleep_rug"][1], meta["sleep_rug"][0])
    set_prop(orig_props["entrance_carpet"], 576, 643)

    set_prop(orig_props["wardrobe"], 68, 74)
    set_prop(orig_props["mirror"], 286, 44)          # Past left HUD box (x=280)
    set_prop(orig_props["window"], 452, 52)          # Floods sunlit crossroads
    set_prop(orig_props["nightstand"], 644, 118)
    set_prop(orig_props["alarm_clock"], 676, 132)
    set_prop(orig_props["bed"], 740, 108)
    set_prop(orig_props["picture_frame"], 886, 58)   # BESIDE bed on clean cream wall (clear floor below!)
    set_prop(orig_props["plant"], 1006, 128)
    set_prop(orig_props["bookshelf"], 1082, 106)

    # Lower-left study desk nook
    set_prop(orig_props["desk"], 132, 396)
    set_prop(orig_props["open_notebook"], 168, 428)
    set_prop(orig_props["lamp"], 242, 420)
    set_prop(orig_props["chair"], 164, 526)

    # Smaller V4 slippers beside bed on sleep zone rug
    slippers_img = pygame.image.load(str(CANDS / "bedroom_candidate_v4_slippers.png"))
    slp_op = slippers_img.get_bounding_rect()
    slp_x, slp_y = 694, 232
    set_prop(
        orig_props["slippers"],
        slp_x,
        slp_y,
        width=32,
        height=20,
        asset="../assets/bedroom/candidates/bedroom_candidate_v4_slippers.png",
        depth_sort_y=slp_y + slp_op.bottom,
    )

    # --- Insert Concept A environmental layers in crisp render order ---
    # Rug/floor glaze layer order: wall_ao -> rugs (sleep/study/reading/entrance) -> sunlight
    prop_group.insert(0, make_img_obj(20, "wall_ao", "wall_ao", 0, 0, *meta["wall_ao"][1], meta["wall_ao"][0], "rug"))
    rug_idx = list(prop_group).index(orig_props["rug"])
    prop_group.insert(rug_idx + 1, make_img_obj(21, "study_rug", "study_rug", 108, 392, *meta["study_rug"][1], meta["study_rug"][0], "rug"))
    prop_group.insert(rug_idx + 2, make_img_obj(22, "reading_rug", "reading_rug", 916, 378, *meta["reading_rug"][1], meta["reading_rug"][0], "rug"))
    prop_group.insert(rug_idx + 3, make_img_obj(23, "window_sunlight", "window_sunlight", 460, 160, *meta["sunlight"][1], meta["sunlight"][0], "rug"))
    prop_group.insert(rug_idx + 4, make_img_obj(24, "lamp_glow_floor", "lamp_glow_floor", 896, 324, *meta["glow_floor"][1], meta["glow_floor"][0], "rug"))

    # Additional Concept A wall props (no invented messages)
    prop_group.append(make_img_obj(25, "corkboard", "corkboard", 362, 56, 80, 56, "../assets/bedroom/candidates/bedroom_candidate_v4_corkboard.png", "wall"))
    prop_group.append(make_img_obj(26, "wall_shelf", "wall_shelf", 632, 40, *meta["wall_shelf"][1], meta["wall_shelf"][0], "wall"))
    prop_group.append(make_img_obj(27, "trailing_vine", "trailing_vine", 974, 38, *meta["trailing_vine"][1], meta["trailing_vine"][0], "wall"))

    # Additional Concept A furniture & grounded props (unique kind == collision prefix!)
    prop_group.append(make_img_obj(28, "plant_left", "plant_left", 44, 248, 64, 96, "../assets/bedroom/sprites/plant.png", "furniture", 248 + 96))
    prop_group.append(make_img_obj(29, "plant_entry", "plant_entry", 496, 594, 64, 96, "../assets/bedroom/sprites/plant.png", "furniture", 594 + 96))
    prop_group.append(make_img_obj(30, "small_stool", "small_stool", 728, 634, *meta["small_stool"][1], meta["small_stool"][0], "furniture", 634 + meta["small_stool"][2].bottom))
    prop_group.append(make_img_obj(31, "floor_books_study", "floor_books_study", 74, 468, *meta["floor_books"][1], meta["floor_books"][0], "furniture", 468 + meta["floor_books"][2].bottom))
    prop_group.append(make_img_obj(32, "floor_books_shelf", "floor_books_shelf", 1162, 234, *meta["floor_books"][1], meta["floor_books"][0], "furniture", 234 + meta["floor_books"][2].bottom))
    prop_group.append(make_img_obj(33, "floor_lamp", "floor_lamp", 932, 358, *meta["floor_lamp"][1], meta["floor_lamp"][0], "furniture", 358 + meta["floor_lamp"][2].bottom))
    prop_group.append(make_img_obj(34, "tea_table", "tea_table", 994, 444, *meta["tea_table"][1], meta["tea_table"][0], "furniture", 444 + meta["tea_table"][2].bottom))
    prop_group.append(make_img_obj(35, "armchair", "armchair", 1064, 412, *meta["armchair"][1], meta["armchair"][0], "furniture", 412 + meta["armchair"][2].bottom))
    prop_group.append(make_img_obj(36, "lamp_glow_desk", "lamp_glow_desk", 212, 388, *meta["glow_desk"][1], meta["glow_desk"][0], "detail"))

    # --- Updated collision rectangles matching Concept A ---
    set_rect(colls["wardrobe_collision"], 76, 160, 80, 62)
    set_rect(colls["nightstand_collision"], 654, 160, 76, 44)
    set_rect(colls["bed_collision"], 746, 160, 116, 102)           # split_y = 52
    set_rect(colls["plant_collision"], 1020, 192, 36, 24)
    set_rect(colls["bookshelf_collision"], 1088, 160, 116, 70)     # split_y = 54
    set_rect(colls["desk_collision"], 142, 424, 140, 88)           # split_y = 28 (walk behind desk!)
    set_rect(colls["chair_collision"], 176, 552, 68, 56)
    set_rect(colls["slippers_collision"], slp_x + slp_op.x, slp_y + slp_op.y + 2, max(16, slp_op.width), max(10, slp_op.height - 2))

    add_rect(coll_group, 110, "plant_left_collision", 58, 312, 36, 24)
    add_rect(coll_group, 111, "plant_entry_collision", 510, 658, 36, 24)
    add_rect(coll_group, 112, "small_stool_collision", 734, 646, 28, 22)
    add_rect(coll_group, 113, "floor_books_study_collision", 80, 480, 30, 22)
    add_rect(coll_group, 114, "floor_books_shelf_collision", 1168, 246, 30, 22)
    add_rect(coll_group, 115, "floor_lamp_collision", 942, 434, 24, 20)
    add_rect(coll_group, 116, "tea_table_collision", 1000, 456, 48, 34)
    add_rect(coll_group, 117, "armchair_collision", 1068, 432, 68, 54)

    ET.indent(tree, space=" ")
    tree.write(V5_TMX, encoding="utf-8", xml_declaration=True)


def main() -> None:
    pygame.init()
    build_floorboards()
    meta = {
        "wall_ao": build_wall_ao(),
        "sleep_rug": build_zone_rug(138, 92, "slate", "bedroom_candidate_v5_sleep_rug.png"),
        "study_rug": build_zone_rug(126, 86, "sage", "bedroom_candidate_v5_study_rug.png"),
        "reading_rug": build_zone_rug(106, 76, "terracotta", "bedroom_candidate_v5_reading_rug.png"),
        "sunlight": build_sunlight(),
        "glow_floor": build_lamp_glow(58, "bedroom_candidate_v5_lamp_glow_floor.png"),
        "glow_desk": build_lamp_glow(46, "bedroom_candidate_v5_lamp_glow_desk.png"),
        "armchair": build_armchair(),
        "floor_lamp": build_floor_lamp(),
        "tea_table": build_tea_table(),
        "wall_shelf": build_wall_shelf(),
        "floor_books": build_floor_books(),
        "small_stool": build_small_stool(),
        "trailing_vine": build_trailing_vine(),
    }
    build_v5_map(meta)
    print(f"Built V5 candidate map and {len(meta)} + 2 assets cleanly: {V5_TMX}")


if __name__ == "__main__":
    main()
