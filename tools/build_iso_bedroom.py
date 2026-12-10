"""Generate Dreamfall's broad, isometric Reality Bedroom with Pygame only."""

from __future__ import annotations

import random
from pathlib import Path

import pygame


ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "bedroom" / "iso"
MAP = ROOT / "maps" / "bedroom.tmx"
ROOM_SIZE = (1280, 736)

INK = (46, 39, 40)
WOOD_DARK = (83, 48, 34)
WOOD = (137, 82, 48)
WOOD_LIGHT = (190, 126, 72)
CREAM = (235, 222, 187)
PAPER = (246, 234, 205)
BLUE = (91, 130, 157)


def surf(size):
    return pygame.Surface(size, pygame.SRCALPHA, 32)


def poly(image, color, points, outline=INK, width=2):
    pygame.draw.polygon(image, color, points)
    if outline:
        pygame.draw.polygon(image, outline, points, width)


def line(image, color, points, width=1):
    pygame.draw.lines(image, color, False, points, width)


def box(image, x, y, w, h, color, outline=INK, radius=0):
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(image, color, rect, border_radius=radius)
    if outline:
        pygame.draw.rect(image, outline, rect, 2, border_radius=radius)


def draw_backdrop():
    image = surf(ROOM_SIZE)
    image.fill((20, 28, 42, 255))
    # Two warm plaster walls meeting at the back, with the floor held forward.
    left_wall = [(-100, 211), (640, 0), (640, 128), (-100, 340)]
    right_wall = [(640, 0), (1380, 211), (1380, 340), (640, 128)]
    poly(image, (189, 185, 151), left_wall, (91, 91, 81), 3)
    poly(image, (211, 204, 169), right_wall, (91, 91, 81), 3)
    random.seed(17)
    for _ in range(540):
        x = random.randrange(0, ROOM_SIZE[0])
        y = random.randrange(8, 342)
        shade = random.choice(((0, 0, 0, 12), (255, 244, 207, 20), (105, 96, 77, 10)))
        if ((x <= 640 and y >= 211 - (x + 100) * 211 / 740 and y <= 340 - (x + 100) * 212 / 740)
                or (x > 640 and y >= (x - 640) * 211 / 740 and y <= 128 + (x - 640) * 212 / 740)):
            pygame.draw.rect(image, shade, (x, y, random.choice((1, 2, 3)), 1))

    # Heavy timber trim follows the perspective edges of the two wall planes.
    line(image, (108, 72, 47), [(-100, 340), (640, 128), (1380, 340)], 11)
    line(image, (209, 151, 91), [(-100, 334), (640, 122), (1380, 334)], 3)
    line(image, (107, 78, 56), [(-100, 211), (640, 0)], 7)
    line(image, (126, 91, 62), [(640, 0), (1380, 211)], 7)
    line(image, (239, 227, 195), [(-90, 218), (635, 11), (1370, 218)], 2)

    floor = [(-100, 340), (640, 128), (1380, 340), (1380, 550), (1050, 704), (230, 704), (-100, 550)]
    # A dark front bevel makes the room read as a raised, three-quarter-view set.
    poly(image, (78, 47, 34), [(-100, 550), (230, 704), (230, 716), (-100, 562)], (51, 37, 34), 2)
    poly(image, (67, 42, 32), [(1050, 704), (1380, 550), (1380, 562), (1050, 716)], (51, 37, 34), 2)
    poly(image, (78, 47, 34), [(230, 704), (1050, 704), (1050, 716), (230, 716)], (51, 37, 34), 2)
    poly(image, (151, 93, 55), floor, (70, 46, 34), 4)

    # Perspective boards broaden toward the player; grain and end joints stay chunky.
    boundaries = []
    for y in range(140, 705, 20):
        if y <= 340:
            t = (y - 128) / 212
            left, right = 640 - 740 * t, 640 + 740 * t
        elif y <= 550:
            left, right = -100, 1380
        else:
            t = (y - 550) / 154
            left, right = -100 + 330 * t, 1380 - 330 * t
        boundaries.append((y, int(left), int(right)))
    for index, (y, left, right) in enumerate(boundaries):
        if right <= left:
            continue
        tone = (159, 101, 60) if index % 2 else (171, 111, 66)
        pygame.draw.line(image, tone, (left, y), (right, y + 1), 2)
        pygame.draw.line(image, (102, 61, 40), (left, y + 3), (right, y + 4), 1)
        span = right - left
        if span > 110:
            joint = left + 55 + (index * 97) % max(1, span - 100)
            pygame.draw.line(image, (104, 62, 41), (joint, y), (joint - 3, y + 18), 2)
            for offset in (22, 46, 71):
                gx = left + (offset * 9 + index * 31) % max(1, span - 16)
                pygame.draw.line(image, (198, 137, 82), (gx, y + 7), (gx + 16, y + 7), 1)
        if index % 3 == 0 and span > 55:
            pygame.draw.rect(image, (76, 48, 35), (left + 18, y + 8, 2, 2))
            pygame.draw.rect(image, (76, 48, 35), (right - 25, y + 8, 2, 2))

    # A clear, carpet-marked opening at the front edge instead of a door sprite.
    line(image, (197, 139, 82), [(488, 624), (640, 694), (792, 624)], 5)
    line(image, (77, 51, 37), [(488, 630), (640, 700), (792, 630)], 3)
    pygame.image.save(image, ART / "room_backdrop.png")


def make_window():
    image = surf((150, 98))
    box(image, 4, 4, 142, 90, WOOD_DARK)
    box(image, 11, 10, 128, 76, (118, 82, 52), None)
    box(image, 17, 15, 116, 65, (112, 161, 183), (72, 56, 45), 2)
    pygame.draw.rect(image, (187, 218, 213), (20, 17, 109, 13))
    pygame.draw.rect(image, (83, 130, 153), (20, 32, 109, 43))
    pygame.draw.rect(image, (225, 212, 175), (71, 16, 5, 65))
    pygame.draw.rect(image, (232, 222, 187), (18, 44, 112, 4))
    # Curtain folds and sill catch the upper-left light.
    poly(image, (135, 95, 66), [(4, 8), (22, 13), (22, 78), (7, 86)], None)
    poly(image, (151, 105, 70), [(146, 8), (128, 13), (128, 78), (143, 86)], None)
    for x in (11, 16, 135, 140):
        pygame.draw.line(image, (214, 170, 104), (x, 12), (x, 78), 2)
    pygame.draw.rect(image, (219, 174, 107), (3, 83, 144, 9), 0)
    pygame.draw.rect(image, INK, (3, 3, 144, 91), 2)
    return image


def make_picture():
    image = surf((100, 88))
    box(image, 3, 3, 94, 82, (99, 58, 37))
    box(image, 9, 9, 82, 70, (202, 151, 91), None)
    box(image, 14, 14, 72, 60, (40, 48, 54), None)
    pygame.draw.rect(image, (101, 147, 168), (17, 17, 66, 29))
    pygame.draw.rect(image, (223, 187, 120), (57, 21, 11, 11))
    poly(image, (66, 94, 90), [(17, 48), (35, 34), (48, 47), (64, 33), (83, 49), (83, 69), (17, 69)], None)
    poly(image, (97, 123, 93), [(17, 56), (39, 43), (57, 57), (72, 47), (83, 57), (83, 69), (17, 69)], None)
    pygame.draw.rect(image, (45, 67, 63), (17, 66, 66, 3))
    pygame.draw.line(image, (231, 194, 132), (9, 5), (90, 5), 2)
    return image


def make_mirror():
    image = surf((76, 112))
    box(image, 6, 3, 64, 106, WOOD_DARK)
    box(image, 12, 9, 52, 94, (160, 184, 179), (70, 55, 44))
    pygame.draw.polygon(image, (197, 216, 201), [(16, 14), (34, 14), (23, 87), (16, 94)])
    pygame.draw.polygon(image, (110, 149, 159), [(40, 16), (59, 12), (59, 94), (30, 94)])
    pygame.draw.line(image, (223, 219, 185), (17, 16), (17, 91), 2)
    pygame.draw.rect(image, WOOD_LIGHT, (8, 99, 60, 6))
    return image


def make_bed():
    image = surf((260, 224))
    pygame.draw.ellipse(image, (35, 25, 24, 85), (22, 126, 224, 78))
    # Frame side faces and feet.
    poly(image, (98, 57, 39), [(15, 62), (132, 111), (132, 177), (15, 124)])
    poly(image, (67, 43, 34), [(132, 111), (246, 62), (246, 126), (132, 177)])
    for x, y in ((27, 117), (121, 158), (226, 112)):
        box(image, x, y, 11, 38, WOOD_DARK)
    # Headboard, mattress, sheet and folded blue blanket.
    poly(image, (105, 65, 43), [(19, 55), (132, 7), (243, 56), (130, 108)])
    pygame.draw.polygon(image, (181, 128, 79), [(28, 56), (132, 12), (232, 56), (130, 99)])
    poly(image, (239, 228, 199), [(31, 62), (131, 20), (228, 62), (129, 108)], (121, 91, 67), 2)
    poly(image, (80, 122, 151), [(31, 62), (226, 62), (214, 80), (130, 108), (43, 80)], (47, 73, 95), 2)
    poly(image, (236, 233, 215), [(40, 56), (80, 39), (111, 52), (70, 70)], (143, 121, 96), 1)
    poly(image, (236, 233, 215), [(83, 75), (121, 58), (151, 71), (111, 89)], (143, 121, 96), 1)
    line(image, (137, 176, 190), [(46, 72), (130, 103), (207, 72)], 2)
    line(image, (255, 245, 217), [(36, 62), (129, 104), (219, 63)], 2)
    return image


def make_nightstand():
    image = surf((112, 106))
    pygame.draw.ellipse(image, (31, 24, 22, 75), (5, 77, 101, 25))
    poly(image, (110, 65, 40), [(54, 10), (105, 34), (55, 59), (7, 34)])
    poly(image, (126, 75, 44), [(7, 34), (55, 59), (55, 91), (7, 66)])
    poly(image, (81, 50, 35), [(55, 59), (105, 34), (105, 67), (55, 91)])
    line(image, (202, 137, 77), [(7, 34), (54, 57), (103, 34)], 3)
    pygame.draw.line(image, (71, 46, 34), (11, 47), (50, 67), 2)
    pygame.draw.line(image, (187, 117, 64), (19, 47), (45, 58), 2)
    box(image, 27, 77, 9, 11, WOOD_DARK, None)
    return image


def make_desk():
    image = surf((230, 162))
    pygame.draw.ellipse(image, (30, 22, 20, 83), (16, 112, 202, 37))
    # Four legs sit beneath a heavy desk top.
    for x, y in ((31, 82), (76, 106), (185, 77), (139, 104)):
        poly(image, (84, 49, 34), [(x, y), (x + 12, y + 5), (x + 12, y + 52), (x, y + 47)], None)
    poly(image, (119, 69, 41), [(13, 58), (121, 12), (218, 52), (111, 102)])
    poly(image, (165, 103, 58), [(13, 58), (111, 102), (111, 119), (13, 73)])
    poly(image, (95, 57, 39), [(111, 102), (218, 52), (218, 68), (111, 119)])
    poly(image, (199, 139, 81), [(20, 57), (121, 18), (207, 53), (110, 94)], None)
    line(image, (228, 167, 103), [(27, 56), (120, 22), (198, 54)], 2)
    box(image, 60, 75, 35, 9, (104, 62, 42), None)
    return image


def make_chair():
    image = surf((120, 136))
    pygame.draw.ellipse(image, (33, 25, 23, 78), (9, 105, 104, 25))
    poly(image, (92, 56, 39), [(38, 11), (88, 31), (88, 72), (38, 53)])
    poly(image, (164, 102, 59), [(44, 18), (81, 33), (81, 60), (44, 46)], None)
    line(image, (208, 145, 88), [(45, 20), (78, 34)], 2)
    for a, b in (((36, 51), (33, 108)), ((85, 69), (88, 113)), ((42, 82), (42, 120)), ((91, 79), (94, 117))):
        pygame.draw.line(image, (75, 47, 34), a, b, 7)
        pygame.draw.line(image, (144, 87, 49), a, b, 3)
    poly(image, (151, 91, 51), [(29, 66), (65, 48), (99, 63), (63, 83)])
    poly(image, (190, 125, 69), [(29, 66), (63, 83), (63, 96), (29, 79)])
    poly(image, (111, 66, 43), [(63, 83), (99, 63), (99, 76), (63, 96)])
    return image


def make_bookshelf():
    image = surf((180, 208))
    pygame.draw.ellipse(image, (31, 22, 20, 88), (12, 183, 158, 22))
    poly(image, (97, 58, 41), [(27, 23), (140, 6), (164, 18), (164, 185), (51, 207), (27, 194)])
    poly(image, (130, 76, 48), [(27, 23), (140, 6), (140, 174), (27, 194)])
    poly(image, (77, 49, 38), [(140, 6), (164, 18), (164, 185), (140, 174)])
    for y in (61, 106, 151):
        pygame.draw.polygon(image, (184, 120, 66), [(31, y), (140, y - 7), (140, y + 1), (31, y + 9)])
        pygame.draw.line(image, (74, 46, 35), (31, y + 9), (140, y + 1), 2)
    colors = ((70, 111, 127), (176, 94, 62), (218, 173, 103), (89, 119, 87), (141, 91, 119))
    for shelf, base in enumerate((57, 102, 147)):
        x = 38 + shelf * 8
        for index in range(5):
            w = 11 + (index % 2) * 3
            h = 23 + ((index + shelf) % 3) * 5
            box(image, x, base - h, w, h, colors[(index + shelf) % len(colors)], (59, 43, 38), 1)
            pygame.draw.line(image, (231, 185, 112), (x + 3, base - h + 4), (x + 3, base - 3), 1)
            x += w + 3
    pygame.draw.line(image, (216, 153, 87), (30, 25), (138, 9), 3)
    return image


def make_plant():
    image = surf((96, 136))
    pygame.draw.ellipse(image, (34, 24, 20, 73), (9, 111, 79, 19))
    # Broad angular leaves and a glazed ceramic pot.
    leaf = (57, 104, 70)
    hi = (94, 143, 82)
    for points, color in (
        ([(47, 73), (17, 46), (12, 22), (31, 35), (51, 68)], leaf),
        ([(48, 74), (71, 40), (84, 16), (82, 47), (54, 79)], hi),
        ([(45, 68), (39, 25), (47, 5), (55, 39), (52, 70)], (75, 127, 78)),
        ([(47, 71), (22, 58), (7, 52), (27, 50), (49, 67)], (76, 133, 79)),
        ([(50, 71), (69, 65), (91, 51), (78, 74), (54, 80)], (65, 115, 68)),
    ):
        poly(image, color, points, (49, 76, 53), 1)
    pygame.draw.line(image, (173, 190, 112), (49, 72), (48, 18), 2)
    poly(image, (146, 79, 49), [(20, 82), (75, 82), (69, 123), (27, 123)])
    poly(image, (197, 115, 65), [(20, 82), (75, 82), (68, 94), (27, 94)])
    pygame.draw.ellipse(image, (87, 54, 39), (19, 77, 58, 17), 2)
    pygame.draw.line(image, (229, 163, 98), (28, 96), (32, 116), 2)
    return image


def make_wardrobe():
    image = surf((164, 222))
    pygame.draw.ellipse(image, (30, 22, 20, 87), (10, 194, 145, 20))
    poly(image, (81, 48, 36), [(22, 22), (128, 4), (153, 16), (153, 192), (47, 217), (22, 203)])
    poly(image, (143, 84, 48), [(22, 22), (128, 4), (128, 182), (22, 203)])
    poly(image, (102, 60, 42), [(128, 4), (153, 16), (153, 192), (128, 182)])
    poly(image, (171, 105, 59), [(31, 34), (75, 27), (75, 189), (31, 198)])
    poly(image, (125, 74, 47), [(80, 26), (119, 19), (119, 180), (80, 187)])
    pygame.draw.rect(image, (224, 168, 95), (68, 101, 5, 13))
    pygame.draw.rect(image, (224, 168, 95), (84, 99, 5, 13))
    pygame.draw.line(image, (224, 153, 85), (32, 35), (73, 29), 2)
    pygame.draw.line(image, (91, 55, 38), (77, 29), (77, 187), 3)
    return image


def make_rug():
    image = surf((320, 190))
    shadow = (32, 25, 24, 60)
    poly(image, shadow, [(160, 9), (310, 81), (160, 179), (8, 101)], None)
    poly(image, (59, 87, 103), [(160, 2), (311, 75), (160, 166), (8, 91)], (52, 45, 43), 3)
    poly(image, (77, 112, 126), [(160, 15), (288, 76), (160, 151), (31, 90)], (195, 166, 118), 2)
    poly(image, (78, 112, 125), [(160, 28), (268, 78), (160, 139), (49, 89)], (150, 153, 134), 1)
    line(image, (211, 191, 146), [(160, 24), (280, 79), (160, 142), (39, 88), (160, 24)], 2)
    for x, y in ((160, 24), (280, 79), (160, 142), (39, 88)):
        pygame.draw.rect(image, (226, 204, 153), (x - 3, y - 2, 6, 5))
    for i in range(7):
        x = 85 + i * 22
        pygame.draw.line(image, (122, 148, 151), (x, 88), (x + 3, 91), 1)
    return image


def make_slippers():
    image = surf((60, 34))
    for x, y, tilt in ((8, 8, 0), (34, 3, 4)):
        pygame.draw.ellipse(image, (32, 23, 20, 68), (x - 3, y + 14, 28, 13))
        poly(image, (91, 63, 49), [(x, y + 6), (x + 17, y + tilt), (x + 23, y + 18), (x + 7, y + 25), (x + 1, y + 19)], (53, 41, 37), 1)
        poly(image, (205, 170, 126), [(x + 3, y + 8), (x + 16, y + 3 + tilt), (x + 19, y + 15), (x + 8, y + 19)], (114, 81, 61), 1)
        pygame.draw.line(image, (237, 210, 166), (x + 5, y + 10), (x + 15, y + 6 + tilt), 2)
    return image


def make_clock():
    image = surf((44, 40))
    pygame.draw.ellipse(image, (55, 38, 33), (4, 5, 37, 33))
    pygame.draw.ellipse(image, (201, 166, 119), (6, 3, 33, 31))
    pygame.draw.ellipse(image, (60, 71, 72), (10, 7, 25, 23))
    pygame.draw.line(image, (245, 228, 185), (22, 18), (22, 10), 2)
    pygame.draw.line(image, (245, 228, 185), (22, 18), (29, 20), 2)
    pygame.draw.rect(image, (201, 166, 119), (5, 0, 8, 4))
    pygame.draw.rect(image, (201, 166, 119), (30, 0, 8, 4))
    return image


def make_notebook():
    image = surf((88, 52))
    pygame.draw.ellipse(image, (32, 24, 20, 60), (3, 39, 82, 10))
    poly(image, (104, 66, 47), [(4, 22), (39, 5), (44, 8), (44, 45), (8, 39)])
    poly(image, (127, 80, 53), [(44, 8), (82, 21), (79, 42), (44, 45)])
    poly(image, (245, 231, 197), [(8, 19), (39, 7), (42, 39), (10, 35)])
    poly(image, (235, 223, 191), [(46, 10), (78, 22), (75, 37), (46, 39)])
    for y in (16, 22, 28):
        pygame.draw.line(image, (147, 160, 151), (13, y), (37, y - 5), 1)
        pygame.draw.line(image, (147, 160, 151), (50, y - 3), (72, y + 4), 1)
    pygame.draw.line(image, (106, 69, 49), (44, 9), (44, 43), 2)
    return image


def make_lamp():
    image = surf((48, 72))
    pygame.draw.ellipse(image, (236, 189, 104, 32), (1, 2, 46, 36))
    poly(image, (185, 127, 74), [(6, 25), (23, 3), (42, 26), (35, 42), (13, 42)])
    pygame.draw.line(image, (231, 195, 137), (13, 27), (35, 27), 2)
    pygame.draw.line(image, (78, 56, 44), (24, 40), (25, 62), 4)
    pygame.draw.ellipse(image, (154, 94, 54), (7, 59, 37, 9))
    pygame.draw.ellipse(image, (216, 145, 83), (7, 56, 37, 8))
    return image


def make_carpet():
    image = surf((240, 116))
    poly(image, (89, 48, 42), [(120, 4), (236, 47), (120, 111), (4, 57)], (54, 38, 36), 2)
    poly(image, (151, 82, 65), [(120, 13), (221, 49), (120, 101), (19, 59)], (213, 161, 109), 2)
    poly(image, (111, 67, 58), [(120, 23), (202, 51), (120, 90), (38, 61)], (197, 149, 101), 1)
    line(image, (231, 190, 130), [(120, 19), (208, 51), (120, 94), (31, 61), (120, 19)], 2)
    for point in ((120, 20), (205, 51), (120, 92), (34, 61)):
        pygame.draw.rect(image, (241, 203, 146), (point[0] - 2, point[1] - 2, 4, 4))
    return image


def make_character_sheet():
    # Draw at 24x32, expand to 32x40, then double for readable 64x80 frames.
    sheet = surf((64 * 4, 80 * 4))
    outline = (42, 37, 40)
    hair = (78, 44, 40)
    hair_hi = (127, 66, 53)
    skin = (218, 164, 124)
    coat = (65, 112, 119)
    coat_hi = (103, 157, 151)
    pants = (55, 56, 69)
    boot = (88, 54, 43)

    for row, direction in enumerate(("down", "left", "right", "up")):
        for frame in range(4):
            raw = surf((24, 32))
            step = (0, 1, 0, -1)[frame]
            # Boots, separate trouser legs, and broad torso give a grounded silhouette.
            pygame.draw.ellipse(raw, (28, 24, 24, 42), (3, 27, 18, 4))
            for x, shift in ((7, -step), (13, step)):
                pygame.draw.rect(raw, outline, (x - 1, 22, 6, 8))
                pygame.draw.rect(raw, pants, (x, 22, 4, 7))
                pygame.draw.rect(raw, (80, 78, 85), (x, 23, 2, 5))
                pygame.draw.rect(raw, outline, (x - 1 + shift, 28, 7, 3))
                pygame.draw.rect(raw, boot, (x + shift, 28, 5, 2))
                pygame.draw.rect(raw, (177, 124, 76), (x + shift, 28, 3, 1))
            pygame.draw.rect(raw, outline, (5, 13, 14, 11))
            pygame.draw.rect(raw, coat, (6, 14, 12, 9))
            pygame.draw.rect(raw, coat_hi, (7, 14, 4, 7))
            pygame.draw.rect(raw, (47, 83, 91), (12, 15, 5, 8))
            pygame.draw.line(raw, (224, 192, 148), (11, 15), (11, 21), 1)
            pygame.draw.rect(raw, outline, (4, 15, 4, 9))
            pygame.draw.rect(raw, coat, (5, 16, 3, 7))
            pygame.draw.rect(raw, skin, (5, 22, 3, 3))
            pygame.draw.rect(raw, outline, (16, 15, 4, 9))
            pygame.draw.rect(raw, coat, (16, 16, 3, 7))
            pygame.draw.rect(raw, skin, (16, 22, 3, 3))
            # Head and hair silhouette; direction changes facial pixels and fringe.
            pygame.draw.rect(raw, outline, (7, 4, 11, 11))
            pygame.draw.rect(raw, skin, (8, 7, 9, 7))
            if direction == "up":
                pygame.draw.rect(raw, hair, (7, 4, 11, 9))
                pygame.draw.rect(raw, hair_hi, (8, 5, 7, 2))
                pygame.draw.rect(raw, hair, (15, 10, 5, 6))
            elif direction in ("left", "right"):
                pygame.draw.rect(raw, hair, (7, 4, 11, 5))
                pygame.draw.rect(raw, hair_hi, (8, 5, 6, 2))
                pygame.draw.rect(raw, skin, (9, 8, 7, 6))
                eye_x = 10 if direction == "left" else 15
                pygame.draw.rect(raw, outline, (eye_x, 10, 1, 2))
                pygame.draw.rect(raw, hair, (16 if direction == "left" else 7, 8, 3, 7))
            else:
                pygame.draw.rect(raw, hair, (7, 4, 11, 5))
                pygame.draw.rect(raw, hair_hi, (8, 5, 7, 2))
                pygame.draw.rect(raw, skin, (8, 8, 9, 6))
                pygame.draw.rect(raw, outline, (9, 10, 2, 2))
                pygame.draw.rect(raw, outline, (14, 10, 2, 2))
                pygame.draw.rect(raw, (171, 90, 84), (11, 13, 3, 1))
            # A small warm hair clip and cross-body strap are visual character cues.
            pygame.draw.rect(raw, (227, 176, 100), (14, 6, 3, 1))
            if direction != "up":
                pygame.draw.line(raw, (179, 133, 86), (9, 15), (16, 22), 1)
                pygame.draw.rect(raw, (205, 153, 92), (15, 20, 3, 3))
            # Add clear stride changes without changing the collision footprint.
            if frame in (1, 3):
                pygame.draw.rect(raw, pants, (6, 24, 4, 4))
                pygame.draw.rect(raw, pants, (14, 22, 4, 5))
            intermediate = pygame.transform.scale(raw, (32, 40))
            doubled = pygame.transform.scale(intermediate, (64, 80))
            sheet.blit(doubled, (frame * 64, row * 80))
    pygame.image.save(sheet, ART / "protagonist_walk.png")


def write_map():
    width, height, tile = 40, 23, 32
    # Outside the isometric floor diamond is blocked; furniture uses object hulls.
    polygon = [(-100, 340), (640, 128), (1380, 340), (1380, 550), (1050, 704), (230, 704), (-100, 550)]

    def inside(x, y):
        result = False
        j = len(polygon) - 1
        for i, (xi, yi) in enumerate(polygon):
            xj, yj = polygon[j]
            if ((yi > y) != (yj > y)) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
                result = not result
            j = i
        return result

    rows = []
    for row in range(height):
        values = []
        for col in range(width):
            samples = ((col * tile + 2, row * tile + 2), (col * tile + 30, row * tile + 2),
                       (col * tile + 2, row * tile + 30), (col * tile + 30, row * tile + 30),
                       (col * tile + 16, row * tile + 16))
            values.append("1" if not any(inside(x, y) for x, y in samples) else "0")
        rows.append(",".join(values))

    props = [
        (1, "rug", "rug", 460, 400, 320, 190, "rug", None, ""),
        (2, "window", "window", 198, 111, 150, 98, "wall", None, "Pale morning light spills across the floor."),
        (3, "picture_frame", "picture_frame", 795, 57, 100, 88, "wall", None, "A little picture you don't remember taking."),
        (4, "mirror", "mirror", 8, 190, 76, 112, "wall", None, "You look more tired than you expected."),
        (5, "bed", "bed", 50, 286, 260, 224, "furniture", "bed_collision", "The sheets are still warm. The alarm says 7:14."),
        (6, "nightstand", "nightstand", 260, 353, 112, 106, "furniture", "nightstand_collision", "A drawer is half open. There is nothing inside."),
        (7, "desk", "desk", 815, 330, 230, 162, "furniture", "desk_collision", "Your notebook is open beside a quiet computer."),
        (8, "chair", "chair", 792, 420, 120, 136, "furniture", "chair_collision", "The chair is slightly out of place."),
        (9, "bookshelf", "bookshelf", 1020, 204, 180, 208, "furniture", "bookshelf_collision", "A row of familiar titles. One space is empty."),
        (10, "plant", "plant", 585, 250, 96, 136, "furniture", "plant_collision", "The leaves turn toward the morning sun."),
        (11, "wardrobe", "wardrobe", 1090, 307, 164, 222, "furniture", "wardrobe_collision", "The wardrobe door is closed."),
        (12, "entrance_carpet", "entrance_carpet", 520, 585, 240, 116, "rug", None, ""),
        (13, "slippers", "slippers", 294, 467, 60, 34, "furniture", "slippers_collision", "One slipper is turned toward the bed."),
        (14, "alarm_clock", "alarm_clock", 291, 342, 44, 40, "detail", None, "7:14 AM. The alarm never went off."),
        (15, "open_notebook", "open_notebook", 883, 369, 88, 52, "detail", None, "The last page is blank except for your name."),
        (16, "lamp", "lamp", 289, 320, 48, 72, "detail", None, "The bedside lamp is still warm to the touch."),
    ]
    colliders = {
        "bed_collision": (84, 441, 184, 48),
        "nightstand_collision": (276, 415, 70, 31),
        "desk_collision": (850, 438, 158, 44),
        "chair_collision": (814, 510, 82, 36),
        "bookshelf_collision": (1039, 366, 145, 42),
        "plant_collision": (604, 360, 55, 23),
        "wardrobe_collision": (1108, 475, 128, 43),
        "slippers_collision": (299, 489, 48, 12),
    }
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<map version="1.10" tiledversion="1.12.2" orientation="orthogonal" renderorder="right-down" width="40" height="23" tilewidth="32" tileheight="32" infinite="0" nextlayerid="7" nextobjectid="109">',
        ' <properties><property name="walkable_polygon" value="-100,340;640,128;1380,340;1380,550;1050,704;230,704;-100,550"/></properties>',
        ' <imagelayer id="1" name="Room Art" offsetx="0" offsety="0"><image source="../assets/bedroom/iso/room_backdrop.png" width="1280" height="736"/></imagelayer>',
    ]
    for layer_id, name in ((2, "Floor"), (3, "Wall Kit"), (4, "Collision")):
        visible = ' visible="0"' if name == "Collision" else ""
        contents = "\n".join(rows) if name == "Collision" else "\n".join([",".join(["0"] * width)] * height)
        out.append(f' <layer id="{layer_id}" name="{name}" width="{width}" height="{height}"{visible}><data encoding="csv">\n{contents}\n </data></layer>')
    out.append(' <objectgroup id="5" name="Bedroom Props">')
    asset_names = {
        "rug": "rug", "window": "window", "picture_frame": "picture_frame", "mirror": "mirror",
        "bed": "bed", "nightstand": "nightstand", "desk": "desk", "chair": "chair",
        "bookshelf": "bookshelf", "plant": "plant", "wardrobe": "wardrobe",
        "entrance_carpet": "entrance_carpet", "slippers": "slippers", "alarm_clock": "alarm_clock",
        "open_notebook": "open_notebook", "lamp": "lamp",
    }
    for oid, name, kind, x, y, w, h, layer, collider, interaction in props:
        asset = f"../assets/bedroom/iso/{asset_names[name]}.png"
        properties = f'<property name="asset" value="{asset}"/><property name="kind" value="{kind}"/><property name="render_layer" value="{layer}"/>'
        if interaction:
            properties += f'<property name="interaction" value="{interaction}"/>'
        out.append(f'  <object id="{oid}" name="{name}" x="{x}" y="{y}" width="{w}" height="{h}"><properties>{properties}</properties><image source="{asset}" width="{w}" height="{h}"/></object>')
    out.append(' </objectgroup>')
    out.append(' <objectgroup id="6" name="Furniture Collision">')
    collision_ids = {"bed_collision": 101, "nightstand_collision": 102, "desk_collision": 103, "chair_collision": 104, "bookshelf_collision": 105, "plant_collision": 106, "wardrobe_collision": 107, "slippers_collision": 108}
    for name, (x, y, w, h) in colliders.items():
        out.append(f'  <object id="{collision_ids[name]}" name="{name}" x="{x}" y="{y}" width="{w}" height="{h}"/>')
    out.append(' </objectgroup>')
    out.append('</map>')
    MAP.write_text("\n".join(out), encoding="utf-8")


def main():
    ART.mkdir(parents=True, exist_ok=True)
    pygame.init()
    draw_backdrop()
    makers = {
        "window": make_window, "picture_frame": make_picture, "mirror": make_mirror,
        "bed": make_bed, "nightstand": make_nightstand, "desk": make_desk,
        "chair": make_chair, "bookshelf": make_bookshelf, "plant": make_plant,
        "wardrobe": make_wardrobe, "rug": make_rug, "slippers": make_slippers,
        "alarm_clock": make_clock, "open_notebook": make_notebook, "lamp": make_lamp,
        "entrance_carpet": make_carpet,
    }
    for name, maker in makers.items():
        pygame.image.save(maker(), ART / f"{name}.png")
    make_character_sheet()
    write_map()
    pygame.quit()
    print(f"Generated Pygame artwork in {ART} and updated {MAP}")


if __name__ == "__main__":
    main()
